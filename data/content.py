CONTENT = {
    "memory": """
## Core Concept
**RAII** (Resource Acquisition Is Initialization): bind resource lifetime to object scope.
Constructor acquires → destructor releases. Works for: memory, file handles, mutexes, serial ports.

In your milking robot: the RS485 port to the milking controller should use RAII — guaranteed close even on exception.

---

## Smart Pointers

### `unique_ptr` — Single Ownership
```cpp
auto sensor = std::make_unique<IMUSensor>("/dev/imu0");
// Automatically deleted when sensor goes out of scope
auto sensor2 = std::move(sensor); // transfer ownership; sensor is now null
```

### `shared_ptr` — Shared Ownership
```cpp
auto lidar = std::make_shared<LidarSensor>();
auto lidar2 = lidar; // ref count = 2
// Deleted when LAST owner goes out of scope
```
> **Warning:** Two `shared_ptr` from the same raw pointer = double free. Always use `make_shared`.

### `weak_ptr` — Non-Owning Observer
```cpp
std::weak_ptr<LidarSensor> observer = lidar;
if (auto ptr = observer.lock()) { ptr->read(); }  // safe
```
Use to break circular `shared_ptr` references.

---

## Non-Copyable RAII (hardware resources)
```cpp
class SerialPort {
public:
    explicit SerialPort(const std::string& dev);
    ~SerialPort();
    SerialPort(const SerialPort&) = delete;            // no copy
    SerialPort& operator=(const SerialPort&) = delete; // no copy
    SerialPort(SerialPort&&) noexcept;                 // move OK
};
```

---

## Classic Trap — Double Free
```cpp
// WRONG
SensorData* raw = new SensorData();
std::shared_ptr<SensorData> p1(raw);
std::shared_ptr<SensorData> p2(raw); // CRASH: double free

// RIGHT
auto p1 = std::make_shared<SensorData>();
auto p2 = p1; // correct
```

---

## Interview Checklist
- Explain RAII in one sentence
- unique_ptr vs shared_ptr — when to use each
- When is weak_ptr needed?
- What is a dangling pointer?
- Spot the double-free trap without being told
""",

    "threading": """
## Core Tools

### `std::thread`
```cpp
std::thread t([]() { processIMU(); });
t.join();   // wait for finish
t.detach(); // run independently (careful — lifecycle issues)
```

### `std::mutex` — mutual exclusion
```cpp
std::mutex mtx;
std::lock_guard<std::mutex> lock(mtx); // RAII lock
// critical section
```

### `std::condition_variable` — thread signaling
```cpp
// Producer
{ std::lock_guard lock(mtx); queue.push(data); }
cv.notify_one();

// Consumer — always use predicate to guard spurious wakeups
std::unique_lock lock(mtx);
cv.wait(lock, [&]{ return !queue.empty(); });
```

### `std::atomic` — lock-free single variable
```cpp
std::atomic<bool> running{true};
std::atomic<float> altitude{0.0f};
altitude.store(sensor.read(), std::memory_order_relaxed);
```

---

## Thread-Safe Queue (memorize this)
```cpp
template<typename T>
class ThreadSafeQueue {
    std::queue<T> q_;
    std::mutex mtx_;
    std::condition_variable cv_;
public:
    void push(T val) {
        { std::lock_guard lock(mtx_); q_.push(std::move(val)); }
        cv_.notify_one();
    }
    T pop() {
        std::unique_lock lock(mtx_);
        cv_.wait(lock, [this]{ return !q_.empty(); });
        T val = std::move(q_.front()); q_.pop();
        return val;
    }
};
```

---

## Deadlock
Thread A holds lock X, waits for Y.
Thread B holds lock Y, waits for X. → Neither progresses.

**Fix:** Always acquire locks in the same order, or use `std::scoped_lock(mtxA, mtxB)`.

## Priority Inversion
Low-priority thread holds a mutex → high-priority thread blocks.
**Fix:** Priority inheritance — `PTHREAD_PRIO_INHERIT`.

---

## Interview Checklist
- Implement a thread-safe queue from scratch
- Explain deadlock scenario + fix
- Explain spurious wakeup + the guard pattern
- atomic vs mutex — when to use each
""",

    "realtime": """
## The Real-Time Rule
Drone control loop runs at **400Hz** → each iteration must complete in ≤ 2.5ms.
A mutex that blocks for 5ms crashes the drone.

---

## Lock-Free SPSC Ring Buffer
```cpp
template<typename T, size_t N>
class RingBuffer {
    std::array<T, N> buf_;
    std::atomic<size_t> head_{0}, tail_{0};
public:
    bool push(const T& val) {
        size_t next = (head_.load(std::memory_order_relaxed) + 1) % N;
        if (next == tail_.load(std::memory_order_acquire)) return false; // full
        buf_[head_] = val;
        head_.store(next, std::memory_order_release);
        return true;
    }
    bool pop(T& val) {
        size_t tail = tail_.load(std::memory_order_relaxed);
        if (tail == head_.load(std::memory_order_acquire)) return false; // empty
        val = buf_[tail];
        tail_.store((tail + 1) % N, std::memory_order_release);
        return true;
    }
};
```
No mutex → no blocking → safe for hard real-time. **SPSC only.**

---

## Watchdog Timer
```cpp
class Watchdog {
    std::atomic<bool> fed_{true};
    std::thread watcher_;
public:
    Watchdog(std::chrono::milliseconds timeout, std::function<void()> on_timeout) {
        watcher_ = std::thread([=, this]() {
            while (true) {
                std::this_thread::sleep_for(timeout);
                if (!fed_.exchange(false)) { on_timeout(); return; }
            }
        });
        watcher_.detach();
    }
    void feed() { fed_.store(true); }
};
```

---

## Priority Inversion (know cold)
- L (low) holds mutex → H (high) waits
- M (medium) preempts L → H blocked by M
- **Fix:** Priority inheritance (`PTHREAD_PRIO_INHERIT`)

## Real-Time Thread Setup (Linux)
```cpp
struct sched_param param{ .sched_priority = 80 };
pthread_setschedparam(pthread_self(), SCHED_FIFO, &param);
mlockall(MCL_CURRENT | MCL_FUTURE); // no page faults
```

---

## Interview Checklist
- Explain priority inversion from memory
- Implement a lock-free ring buffer
- Why is malloc dangerous in RT threads?
- What does mlockall do?
""",

    "statemachine": """
## Why State Machines?
Autonomous systems have discrete behavioral modes.
A drone is not "flying" — it's in IDLE, ARMED, TAKEOFF, HOVER, MISSION, RTL, LAND, or EMERGENCY.

---

## Drone State Graph
```
IDLE → ARMED → TAKEOFF → HOVER → MISSION → RTL → LAND → IDLE
                    ↑                               ↓
               EMERGENCY ←—————— (from any state) ——→
```

---

## C++ Implementation
```cpp
enum class DroneState { IDLE, ARMED, TAKEOFF, HOVER, MISSION, RTL, LAND, EMERGENCY };

class DroneFSM {
    DroneState current_ = DroneState::IDLE;
    std::unordered_map<DroneState,
                       std::unordered_set<DroneState>> valid_;
public:
    DroneFSM() {
        valid_[DroneState::IDLE]    = {DroneState::ARMED};
        valid_[DroneState::ARMED]   = {DroneState::TAKEOFF, DroneState::IDLE};
        valid_[DroneState::TAKEOFF] = {DroneState::HOVER, DroneState::EMERGENCY};
        valid_[DroneState::HOVER]   = {DroneState::MISSION, DroneState::RTL, DroneState::EMERGENCY};
        // ...
    }
    bool transition(DroneState next) {
        if (!valid_[current_].count(next)) return false; // rejected
        onExit(current_);
        current_ = next;
        onEnter(next);
        return true;
    }
    void triggerEmergency() { current_ = DroneState::EMERGENCY; }
};
```

---

## Your Milking Robot Equivalent
```
IDLE → APPROACH → ATTACH → MILK → DETACH → CLEAN → IDLE
                                              ↓
                                         EMERGENCY
```
You already built this. Drones use the same pattern.

---

## Interview Checklist
- Draw the drone state machine from memory
- Implement transition validation in C++
- Explain thread-safety for state transitions
- Map your milking robot to this FSM pattern
""",

    "pid": """
## The Formula
```
output = Kp × error + Ki × integral + Kd × derivative

error      = target - measured
integral  += error × dt
derivative = -(measured - prev_measured) / dt  // on measurement
```

---

## What Each Term Does
| Term | Effect when too high | Effect when too low |
|------|---------------------|---------------------|
| **Kp** | Oscillation | Slow response |
| **Ki** | Windup / instability | Steady-state offset |
| **Kd** | Noise amplification | Sluggish damping |

---

## Integral Windup — Critical
If drone is far from target for a long time, integral grows unboundedly.
When it reaches target → massive overshoot.

**Fix: clamp the integral**
```cpp
integral_ += error * dt;
integral_ = std::clamp(integral_, -limit_, limit_);
```

---

## PID Class (write from memory in interview)
```cpp
class PID {
public:
    PID(float kp, float ki, float kd, float limit = 10.f)
        : kp_(kp), ki_(ki), kd_(kd), limit_(limit) {}

    float update(float target, float measured, float dt) {
        float error = target - measured;
        integral_ = std::clamp(integral_ + error * dt, -limit_, limit_);
        float deriv = -(measured - prev_) / dt;
        prev_ = measured;
        return kp_ * error + ki_ * integral_ + kd_ * deriv;
    }
    void reset() { integral_ = 0; prev_ = 0; }
private:
    float kp_, ki_, kd_, limit_;
    float integral_ = 0, prev_ = 0;
};
```

---

## Cascade PID (drones use this)
```
target_position → [Position PID] → velocity_setpoint
velocity_setpoint → [Velocity PID] → throttle
```
Outer loop slow (2–10Hz), inner loop fast (50–400Hz).

---

## Interview Checklist
- Write a PID class from scratch in 5 minutes
- Explain integral windup and the fix
- Explain derivative kick and the fix
- Know what each term does if too high/too low
""",

    "mavlink": """
## MAVLink Protocol
Lightweight binary messaging protocol for drones.
Used by PX4, ArduPilot, QGroundControl.
Runs over UDP (real-time) or serial (direct FC connection).

**Every message has:** system ID, component ID, message type, payload.

### Key Messages
| Message | Purpose |
|---------|---------|
| HEARTBEAT | Health check at 1Hz |
| GLOBAL_POSITION_INT | GPS position |
| ATTITUDE | Roll/pitch/yaw |
| COMMAND_LONG | Arm, takeoff, RTL, land |
| SET_MODE | Change flight mode |
| MISSION_ITEM | Waypoints |

---

## PX4 Architecture
```
Sensors → uORB → EKF2 (estimator) → Controllers → Mixer → ESCs
                      ↑
                  Commander (state machine: MANUAL / AUTO / OFFBOARD)
```

### OFFBOARD Mode — Most Relevant for This Role
Your companion computer sends setpoints. PX4 handles stabilization.
```python
# Must send setpoints at >2Hz or PX4 exits OFFBOARD
connection.mav.set_position_target_local_ned_send(...)
```

### uORB — PX4's Internal Pub/Sub
Like ROS2 topics but in-process and much faster.
```cpp
uORB::Subscription<vehicle_local_position_s> pos_sub{ORB_ID(vehicle_local_position)};
vehicle_local_position_s pos;
pos_sub.copy(&pos); // get latest
```

---

## ROS2 Key Concepts
| Concept | Description |
|---------|-------------|
| Node | One process, one responsibility |
| Topic | Pub/sub, fire-and-forget |
| Service | Request/response |
| Action | Long-running task with feedback |
| QoS | Reliability policy (like TCP vs UDP) |

### Relevant Topics (PX4 ↔ ROS2)
- `/fmu/out/vehicle_local_position` — drone position
- `/fmu/out/vehicle_attitude` — orientation
- `/fmu/in/trajectory_setpoint` — where you want it to go

---

## Interview Checklist
- Explain MAVLink in 30 seconds
- OFFBOARD vs MISSION mode
- What happens if setpoints stop?
- uORB as ROS2 analogy
""",

    "linux": """
## Debugging Tools

### gdb — The Essential Debugger
```bash
gdb ./drone_app
run
bt                       # backtrace — where did it crash?
thread apply all bt      # ALL threads — find deadlock
info threads             # list threads
print variable_name      # inspect value
watch variable           # break when variable changes
```

### valgrind — Memory & Race Conditions
```bash
valgrind --leak-check=full ./app        # memory leaks
valgrind --tool=helgrind ./app          # data races
valgrind --tool=massif ./app            # heap profiling
```
Also: compile with `-fsanitize=address,thread` for runtime detection.

### strace — System Call Tracing
```bash
strace ./app                   # trace all syscalls
strace -p <PID>                # attach to running process
strace -e trace=read,write ./app  # filter specific calls
strace -T ./app                # show time per syscall
```
Use to find: file not found, permission denied, blocking I/O, unexpected network.

---

## Networking

### TCP vs UDP
| | TCP | UDP |
|--|-----|-----|
| Reliability | Guaranteed | Best effort |
| Latency | Higher | Lower |
| Use in drones | Commands, config | MAVLink telemetry, video |

### UDP Socket (from memory)
```cpp
// Send
int sock = socket(AF_INET, SOCK_DGRAM, 0);
sockaddr_in dest{.sin_family=AF_INET, .sin_port=htons(14550)};
inet_pton(AF_INET, "127.0.0.1", &dest.sin_addr);
sendto(sock, data, len, 0, (sockaddr*)&dest, sizeof(dest));

// Receive
bind(sock, (sockaddr*)&addr, sizeof(addr));
recvfrom(sock, buf, sizeof(buf), 0, nullptr, nullptr);
```

---

## Real-Time Scheduling
```bash
chrt -f 80 ./control_loop        # run with SCHED_FIFO priority 80
```

---

## Interview Checklist
- gdb commands for deadlock diagnosis
- Explain valgrind output
- Write a UDP socket from memory
- TCP vs UDP — when to use each for drones
- How to find a race condition in production
""",

    "sysdesign": """
## Architecture Overview
```
[Companion Computer]
  Perception Node ──┐
  Sensor Fusion  ──▶  Mission Manager (FSM)
  Navigation     ──┘        │
                     Setpoint Publisher
                             │ MAVLink OFFBOARD
                    [Flight Controller (PX4)]
                     EKF2 → Attitude Ctrl → ESCs
```

---

## Key Design Decisions

### Companion vs FC Split
- **FC (PX4):** attitude control at 400Hz, EKF2, mixer
- **Companion:** perception, path planning, mission logic, your C++ code

### Communication Between Components
Use **pub/sub** (ROS2 topics or uORB):
- Decouples producers from consumers
- Components testable independently
- Easy to add new subscribers (e.g., logger, GCS relay)

### Fault Tolerance Layers
1. Hardware redundancy (dual IMU, dual GPS)
2. Sensor plausibility checks (reject outliers)
3. Watchdog timers on critical threads
4. State machine with EMERGENCY reachable from any state
5. Graceful degradation: GPS lost → dead reckoning for 5s → RTL

---

## End-to-End: Fly to Waypoint
1. Mission Manager loads waypoints
2. Navigation computes path (A*)
3. Setpoint Publisher sends position setpoints at 50Hz via MAVLink
4. PX4 controls attitude/throttle to follow
5. EKF2 fuses IMU + GPS + baro → position estimate
6. When position error < 0.5m → trigger next action

---

## RT Requirements by Component
| Component | Rate | Hard RT? |
|-----------|------|----------|
| PX4 attitude control | 400Hz | Yes (in FC) |
| OFFBOARD setpoints | 50Hz | Yes (must arrive) |
| Sensor fusion EKF | 100Hz | Soft |
| Path planning | 2–10Hz | Soft |
| Perception | 20–30Hz | Soft |

---

## Interview Checklist
- Draw the architecture from memory in 2 minutes
- Explain OFFBOARD mode and its timeout behavior
- Handle 3 failure scenarios (GPS loss, camera fail, comms loss)
- Walk through one waypoint end-to-end
- Connect your milking robot architecture to this design
""",

    "behavioral": """
## Your Core Story (60 seconds)
> "I spent the last 4 years building the brain of an autonomous milking robot —
> the decision-making system, database infrastructure, and all communication layers
> between software and hardware. Real-time control, hardware-software integration,
> autonomous decision-making under uncertainty — these are my domain.
> Drones apply the same engineering problems at a higher consequence level. That's what draws me to it."

---

## STAR Stories

### Complex Technical Project
**S:** Needed to build the autonomous decision-making system at Dairycs from scratch.
**T:** Design the architecture, implement in C++/Python, integrate with motion controller (RS485) and milking controller (UART/TCP).
**A:** State machine for high-level behavior, PID for arm positioning, lock-free queues between sensor and control threads. Built MongoDB schema for session data.
**R:** System went to production on multiple farms. Fully autonomous milking cycles.

### Hard Production Bug
**S:** Robot failing mid-milking 1 in 200 cycles. No consistent error.
**T:** Find root cause in a system I couldn't easily reproduce in the lab.
**A:** Added timestamped logging at every state transition. Added watchdog dumping state before reset. After 3 days of production logs: race condition between RS485 receive thread and decision thread on a shared struct.
**R:** Fixed with mutex. Eliminated. Lesson: always protect shared state even when reads seem "safe."

### Technical Disagreement
**S:** Colleague wanted 1kHz polling loop for sensor state.
**T:** Believed this would saturate CPU and increase latency.
**A:** Benchmarked both approaches. Presented at design review. Proposed hybrid: interrupt-driven for critical sensors, polled at lower rate for others.
**R:** Adopted hybrid. CPU load dropped 40%, critical path latency improved.

---

## Questions to Ask the Interviewer
1. What does your software stack look like — FC, companion, GCS split?
2. How do you test autonomous behavior before real flight?
3. What's the hardest real-time challenge you're still working on?
4. What's your CI/CD pipeline for drone software?
5. What's the team's current C++ vs Python split?

---

## Interview Checklist
- Practice core story — 60 seconds, no notes
- Practice each STAR story out loud — 2 minutes each
- Prepare "why drones?" in one sentence
- Have 3 questions ready
"""
}
