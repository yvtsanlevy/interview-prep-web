QUIZ_DATA = {
    "memory": [
        {
            "question": "What does RAII stand for?",
            "options": [
                "Resource Allocation Is Independent",
                "Resource Acquisition Is Initialization",
                "Runtime Allocation Is Immediate",
                "Resource Assignment In Initialize"
            ],
            "correct": 1,
            "explanation": "RAII ties resource lifetime to object scope. Constructor acquires, destructor releases."
        },
        {
            "question": "Which smart pointer enforces single ownership of a resource?",
            "options": ["shared_ptr", "weak_ptr", "raw pointer", "unique_ptr"],
            "correct": 3,
            "explanation": "unique_ptr cannot be copied — only moved. Perfect for hardware resources like serial ports."
        },
        {
            "question": "What happens if you construct two shared_ptr objects from the same raw pointer?",
            "options": [
                "They share the reference count correctly",
                "The second one becomes null",
                "Double free when both are destroyed",
                "Compile error"
            ],
            "correct": 2,
            "explanation": "Each shared_ptr tracks its own ref count. Both reach 0 independently → double free. Always use make_shared."
        },
        {
            "question": "What is a dangling pointer?",
            "options": [
                "A null pointer",
                "A pointer to memory that has already been freed",
                "A void pointer",
                "A pointer to a stack variable after return"
            ],
            "correct": 1,
            "explanation": "Dereferencing a dangling pointer is undefined behavior. Smart pointers eliminate this class of bug."
        },
        {
            "question": "What does std::move() do to a unique_ptr?",
            "options": [
                "Copies the underlying object",
                "Deletes the object",
                "Transfers ownership, leaving the source as null",
                "Increments the reference count"
            ],
            "correct": 2,
            "explanation": "std::move enables transfer of ownership. After the move, the source unique_ptr is null."
        },
        {
            "question": "When should you use weak_ptr?",
            "options": [
                "When you want faster access than shared_ptr",
                "To break circular references between shared_ptrs",
                "As a replacement for unique_ptr",
                "For thread-safe access to shared data"
            ],
            "correct": 1,
            "explanation": "Circular shared_ptrs never reach ref count 0 → memory leak. weak_ptr observes without owning."
        },
        {
            "question": "Which is the safest way to create a shared_ptr?",
            "options": [
                "shared_ptr<T>(new T())",
                "new shared_ptr<T>()",
                "std::make_shared<T>()",
                "shared_ptr<T>::create()"
            ],
            "correct": 2,
            "explanation": "make_shared allocates the object and control block together — one allocation, no double-free risk."
        }
    ],

    "threading": [
        {
            "question": "What is a race condition?",
            "options": [
                "When a thread runs too fast",
                "When two threads compete for CPU time",
                "When two threads access shared data concurrently and at least one writes",
                "When a mutex is not locked"
            ],
            "correct": 2,
            "explanation": "Result depends on thread scheduling order — undefined behavior. Fix with mutex or atomic."
        },
        {
            "question": "When is std::atomic sufficient instead of std::mutex?",
            "options": [
                "Always — atomics are always faster and safer",
                "When protecting a single variable read/write",
                "When protecting multiple related variables together",
                "Never — always use mutex for correctness"
            ],
            "correct": 1,
            "explanation": "atomic guarantees atomicity for one variable. If you need multiple variables to change together as a unit, use mutex."
        },
        {
            "question": "What is a spurious wakeup?",
            "options": [
                "A thread waking up before its sleep timer expires",
                "condition_variable::wait() returning even though notify was not called",
                "A thread that crashes on wakeup",
                "A mutex unlocking itself"
            ],
            "correct": 1,
            "explanation": "Always use the predicate form: cv.wait(lock, predicate) to guard against spurious wakeups."
        },
        {
            "question": "What causes a deadlock?",
            "options": [
                "Too many threads running simultaneously",
                "Using std::atomic incorrectly",
                "Thread A holds lock X waiting for Y while Thread B holds Y waiting for X",
                "A mutex that is never unlocked"
            ],
            "correct": 2,
            "explanation": "Circular lock dependency. Fix: always acquire locks in the same order, or use std::scoped_lock for multiple mutexes."
        },
        {
            "question": "What is the correct RAII wrapper for locking a std::mutex?",
            "options": [
                "std::thread",
                "std::lock_guard or std::unique_lock",
                "std::atomic_flag",
                "std::shared_ptr<std::mutex>"
            ],
            "correct": 1,
            "explanation": "lock_guard for simple scoped locking. unique_lock when you need manual unlock or condition_variable."
        },
        {
            "question": "What does t.detach() do?",
            "options": [
                "Stops the thread immediately",
                "Waits for the thread to finish",
                "Lets the thread run independently — it is no longer joinable",
                "Pauses the thread until resumed"
            ],
            "correct": 2,
            "explanation": "After detach(), you lose the ability to join. If the thread accesses locals that go out of scope, it's UB."
        },
        {
            "question": "Which is the thread-safe queue pattern for producer-consumer?",
            "options": [
                "std::queue protected by std::atomic",
                "std::queue + std::mutex + std::condition_variable",
                "std::vector with push_back",
                "std::deque with a spin-lock"
            ],
            "correct": 1,
            "explanation": "mutex protects the queue; condition_variable lets the consumer sleep until data is available."
        }
    ],

    "realtime": [
        {
            "question": "Why is malloc() dangerous in real-time threads?",
            "options": [
                "It is not thread-safe",
                "It can cause unpredictable latency due to kernel calls and page faults",
                "It leaks memory in embedded systems",
                "It is too slow for any embedded use"
            ],
            "correct": 1,
            "explanation": "malloc may trigger a page fault, call into the kernel, or block on the allocator lock — all unbounded latency."
        },
        {
            "question": "What is priority inversion?",
            "options": [
                "A high-priority thread preempting a low-priority one",
                "Setting thread priorities in reverse order by mistake",
                "A low-priority thread blocking a high-priority one via a shared mutex",
                "When SCHED_FIFO is not configured"
            ],
            "correct": 2,
            "explanation": "H waits for mutex held by L. M preempts L. H is now blocked by M (lower priority). Fix: priority inheritance."
        },
        {
            "question": "What is the key advantage of a lock-free SPSC ring buffer?",
            "options": [
                "Supports unlimited producers and consumers",
                "Never blocks — no mutex, no priority inversion, no deadlock",
                "Uses less memory than a std::queue",
                "Automatically resizes when full"
            ],
            "correct": 1,
            "explanation": "SPSC = single producer, single consumer. Uses atomics only — zero blocking, safe in hard RT context."
        },
        {
            "question": "What does a software watchdog timer do?",
            "options": [
                "Measures elapsed time between log statements",
                "Monitors system temperature",
                "Triggers recovery if a monitored thread stops feeding it within a timeout",
                "Logs timestamps to persistent storage"
            ],
            "correct": 2,
            "explanation": "The monitored thread calls feed() periodically. If it hangs and stops feeding, the watchdog triggers failsafe."
        },
        {
            "question": "Which Linux scheduling policy provides deterministic latency for RT threads?",
            "options": ["SCHED_OTHER (default)", "SCHED_BATCH", "SCHED_FIFO", "SCHED_IDLE"],
            "correct": 2,
            "explanation": "SCHED_FIFO: once running, a thread is not preempted by lower-priority threads. Priority range 1-99."
        },
        {
            "question": "What does mlockall(MCL_CURRENT | MCL_FUTURE) do?",
            "options": [
                "Locks all mutexes in the process",
                "Prevents the process from spawning new threads",
                "Locks all memory pages into RAM — prevents page faults at runtime",
                "Sets maximum memory usage for the process"
            ],
            "correct": 2,
            "explanation": "Page faults are unpredictable latency spikes. mlockall ensures all memory is resident before RT threads start."
        }
    ],

    "statemachine": [
        {
            "question": "What is the main advantage of a state machine over if-else chains?",
            "options": [
                "Faster execution at runtime",
                "Explicit, testable transitions that prevent invalid state combinations",
                "Uses less memory",
                "Easier to write quickly"
            ],
            "correct": 1,
            "explanation": "With FSM, invalid transitions are rejected by design. With if-else, invalid combinations are easy to miss."
        },
        {
            "question": "From any drone state, which transition must always be possible?",
            "options": ["RTL", "LAND", "IDLE", "EMERGENCY"],
            "correct": 3,
            "explanation": "EMERGENCY is reachable from any state. Any failure condition must be able to trigger it immediately."
        },
        {
            "question": "In a drone state machine, which transition is INVALID?",
            "options": [
                "HOVER → MISSION",
                "TAKEOFF → HOVER",
                "IDLE → MISSION",
                "MISSION → RTL"
            ],
            "correct": 2,
            "explanation": "IDLE → MISSION skips ARMED and TAKEOFF. The drone must arm and reach altitude before starting a mission."
        },
        {
            "question": "What is the safest way to make state transitions thread-safe?",
            "options": [
                "Use std::atomic for the state variable",
                "Process all transitions on a single dedicated thread via an event queue",
                "Use one mutex per state",
                "Make all states immutable objects"
            ],
            "correct": 1,
            "explanation": "A single thread processing an event queue serializes all transitions naturally — no lock contention."
        },
        {
            "question": "What are onEnter() and onExit() callbacks used for in a state machine?",
            "options": [
                "Logging state names for debugging only",
                "Executing side effects when entering or leaving a state",
                "Validating the transition is allowed",
                "Notifying the GCS of state changes"
            ],
            "correct": 1,
            "explanation": "onEnter: start hover controllers. onExit: save mission log. Separates behavior from transition logic."
        }
    ],

    "pid": [
        {
            "question": "What does the Integral (I) term correct for?",
            "options": ["Oscillation", "Noise in sensor readings", "Steady-state error", "Overshoot during acceleration"],
            "correct": 2,
            "explanation": "If the drone hovers 0.1m below target forever, the error never reaches 0. The I term accumulates and pushes it up."
        },
        {
            "question": "What is integral windup?",
            "options": [
                "The integral term accumulating while output is saturated, causing large overshoot when saturation ends",
                "The Ki gain being set too high",
                "The integral oscillating at high frequency",
                "Integration drift due to floating point errors"
            ],
            "correct": 0,
            "explanation": "Fix: clamp the integral to ±limit. Or use anti-windup: only integrate when output is not saturated."
        },
        {
            "question": "What happens when Kp is set too high?",
            "options": [
                "Slow, sluggish response",
                "Steady-state offset remains",
                "Oscillation — the system keeps overshooting and correcting",
                "The integral saturates immediately"
            ],
            "correct": 2,
            "explanation": "Start with Ki=Kd=0. Increase Kp until you see oscillation, then back off 20-30%."
        },
        {
            "question": "What does 'derivative on measurement' mean, and why is it used?",
            "options": [
                "Measuring the derivative of thrust",
                "Computing D from -(measurement - prev_measurement)/dt to avoid derivative kick on setpoint change",
                "Using a low-pass filter on the D term",
                "Replacing the D term with a Kalman filter"
            ],
            "correct": 1,
            "explanation": "If setpoint changes suddenly, (error - prev_error)/dt spikes. Using measurement instead avoids this kick."
        },
        {
            "question": "What is a cascade PID?",
            "options": [
                "Two PID controllers running in parallel on the same signal",
                "An outer loop whose output is the setpoint of an inner loop",
                "A PID with variable gains that change over time",
                "Multiple I terms stacked to reduce windup"
            ],
            "correct": 1,
            "explanation": "Example: position PID outputs velocity setpoint → velocity PID outputs throttle. Outer loop slower, inner loop faster."
        },
        {
            "question": "What does the D (Derivative) term do?",
            "options": [
                "Eliminates steady-state error",
                "Amplifies the proportional response at high speeds",
                "Dampens oscillation by reacting to the rate of error change",
                "Accumulates past errors"
            ],
            "correct": 2,
            "explanation": "D acts like a damper. It pushes back when error is changing fast — prevents overshoot."
        }
    ],

    "mavlink": [
        {
            "question": "What is MAVLink?",
            "options": [
                "A flight controller firmware like PX4",
                "A lightweight binary messaging protocol used for drone communication",
                "A ROS2 package for drone navigation",
                "A GPS data format"
            ],
            "correct": 1,
            "explanation": "MAVLink is used between FC, companion computer, and GCS. Binary, lightweight, runs over UDP/serial/USB."
        },
        {
            "question": "What is OFFBOARD mode in PX4?",
            "options": [
                "The drone flying without GPS",
                "Manual RC control with no stabilization",
                "An external computer sending position/velocity setpoints to PX4",
                "The drone executing a pre-loaded waypoint mission"
            ],
            "correct": 2,
            "explanation": "In OFFBOARD mode, your code is the brain. PX4 handles low-level stabilization. You send setpoints via MAVLink."
        },
        {
            "question": "What happens if OFFBOARD setpoints stop arriving?",
            "options": [
                "The drone hovers indefinitely at last position",
                "PX4 crashes and reboots",
                "PX4 exits OFFBOARD mode and enters failsafe (RTL or hover)",
                "Nothing — the last setpoint is held forever"
            ],
            "correct": 2,
            "explanation": "PX4 requires setpoints at >2Hz. If they stop, it exits OFFBOARD. Your watchdog must handle this."
        },
        {
            "question": "What is uORB in PX4?",
            "options": [
                "The binary format for MAVLink messages",
                "PX4's internal publish-subscribe middleware for inter-module communication",
                "A ROS2-to-PX4 bridge library",
                "The EKF2 position estimator"
            ],
            "correct": 1,
            "explanation": "uORB is like ROS2 topics but in-process and much faster. Sensors publish, estimators and controllers subscribe."
        },
        {
            "question": "In ROS2, what is the difference between a Topic and a Service?",
            "options": [
                "Topics are faster; services are more reliable",
                "Topics are publish-subscribe (no response); services are request-response",
                "Services support multiple subscribers; topics do not",
                "Topics require message acknowledgment; services do not"
            ],
            "correct": 1,
            "explanation": "Use topics for continuous data streams (sensor readings). Use services for one-off operations (arm, change mode)."
        },
        {
            "question": "What is the minimum rate at which OFFBOARD setpoints must be sent to PX4?",
            "options": ["1 Hz", "2 Hz", "10 Hz", "50 Hz"],
            "correct": 1,
            "explanation": "Below 2Hz, PX4 considers the companion computer lost and exits OFFBOARD mode."
        }
    ],

    "linux": [
        {
            "question": "Which tool detects memory leaks in C++ programs?",
            "options": [
                "strace",
                "gdb",
                "valgrind --leak-check=full",
                "htop"
            ],
            "correct": 2,
            "explanation": "valgrind instruments your program and reports leaked allocations with stack traces."
        },
        {
            "question": "Which gdb command shows stack traces for ALL threads?",
            "options": [
                "info threads",
                "bt all",
                "thread apply all bt",
                "show stacks"
            ],
            "correct": 2,
            "explanation": "Essential for diagnosing deadlocks — you can see which thread holds which mutex."
        },
        {
            "question": "What does strace do?",
            "options": [
                "Traces C++ function calls",
                "Traces all system calls made by a process",
                "Profiles CPU usage per function",
                "Detects race conditions"
            ],
            "correct": 1,
            "explanation": "Use strace to find: file not found, permission denied, unexpected blocking calls, network activity."
        },
        {
            "question": "For high-frequency real-time drone telemetry, which protocol should you choose?",
            "options": [
                "TCP — guaranteed delivery is critical",
                "UDP — low overhead, low latency",
                "HTTP — widely supported",
                "UART — most reliable"
            ],
            "correct": 1,
            "explanation": "MAVLink uses UDP. For 100Hz telemetry, you want low latency over guaranteed delivery. Missed packets are acceptable."
        },
        {
            "question": "What is the difference between a process and a thread?",
            "options": [
                "Threads are faster than processes in all cases",
                "Processes share memory; threads have separate memory spaces",
                "Threads share address space with siblings; processes have separate address spaces",
                "There is no meaningful difference in Linux"
            ],
            "correct": 2,
            "explanation": "Threads share heap, globals, file descriptors. Context switch between threads is cheaper than between processes."
        },
        {
            "question": "Which tool detects data races at runtime?",
            "options": [
                "valgrind --leak-check=full",
                "strace -e trace=all",
                "valgrind --tool=helgrind",
                "gdb watchpoints"
            ],
            "correct": 2,
            "explanation": "Helgrind instruments lock operations and detects conflicting accesses to shared data."
        },
        {
            "question": "How do you set real-time scheduling priority for a thread on Linux?",
            "options": [
                "nice -n -20 ./app",
                "pthread_setschedparam with SCHED_FIFO and priority 1-99",
                "export RT_PRIORITY=80",
                "chown root ./app && chmod +s ./app"
            ],
            "correct": 1,
            "explanation": "SCHED_FIFO with high priority ensures the RT thread is not preempted by lower-priority threads."
        }
    ],

    "sysdesign": [
        {
            "question": "In a drone SW stack, what is the flight controller (PX4) responsible for?",
            "options": [
                "Mission planning and waypoint navigation",
                "Computer vision and obstacle detection",
                "Low-level attitude and rate control (stabilization)",
                "MAVLink communication with the ground station"
            ],
            "correct": 2,
            "explanation": "PX4 runs the inner control loops at 400Hz. Your code on the companion computer handles the high-level logic."
        },
        {
            "question": "What is the role of the companion computer in a drone?",
            "options": [
                "Running attitude PID loops at high frequency",
                "High-level logic: perception, planning, mission management",
                "Controlling the ESCs directly via PWM",
                "Storing GPS waypoints in flash memory"
            ],
            "correct": 1,
            "explanation": "Companion (Jetson, RPi, etc.) runs your code. FC runs stabilization. They communicate via MAVLink."
        },
        {
            "question": "How should you handle a GPS loss scenario in an autonomous drone?",
            "options": [
                "Land immediately at current position",
                "Continue the mission using the last known GPS position",
                "Hold position with IMU dead reckoning briefly, then trigger RTL or land",
                "Switch to full manual mode"
            ],
            "correct": 2,
            "explanation": "IMU dead reckoning drifts fast. You can hold for a few seconds, but must trigger RTL/land before drift is dangerous."
        },
        {
            "question": "What is the best architecture for communication between drone software components?",
            "options": [
                "Direct function calls between all components",
                "Shared global variables with mutex protection",
                "Publish-subscribe messaging (ROS2 topics / uORB) for decoupling",
                "REST API calls between components"
            ],
            "correct": 2,
            "explanation": "Pub/sub decouples producers from consumers. Components can be tested independently. Easy to add new subscribers."
        },
        {
            "question": "To test autonomous drone behavior safely before real flight, you should use:",
            "options": [
                "Fly at low altitude first",
                "Software-in-the-loop (SITL) simulation with PX4 Gazebo",
                "Unit tests only",
                "Test on a tethered drone"
            ],
            "correct": 1,
            "explanation": "SITL runs the full PX4 stack in simulation. Your companion computer code connects exactly as in real flight — no risk."
        }
    ],

    "behavioral": [
        {
            "question": "When asked 'Tell me about a complex project', which structure is most effective?",
            "options": [
                "List all technologies you used in the project",
                "Describe the full project timeline chronologically",
                "Situation → Task → Action → Result (STAR format)",
                "Focus on what went wrong and how you recovered"
            ],
            "correct": 2,
            "explanation": "STAR keeps you focused and gives the interviewer a complete picture: context → your role → what you did → impact."
        },
        {
            "question": "Your milking robot experience is relevant to this drone job because:",
            "options": [
                "Both involve agricultural settings",
                "The communication protocols are identical",
                "Real-time control, hardware integration, and autonomous decision-making are the same engineering challenges",
                "Both systems use ROS2"
            ],
            "correct": 2,
            "explanation": "Domain changes, engineering problems don't. Frame every answer around transferable skills, not domain differences."
        },
        {
            "question": "When you technically disagree with a colleague's approach, the best action is:",
            "options": [
                "Override the decision if you are more senior",
                "Accept it and move on to avoid conflict",
                "Prepare benchmark data or analysis supporting your position and present it respectfully",
                "Escalate to your manager immediately"
            ],
            "correct": 2,
            "explanation": "Data beats opinions. This shows leadership (pushing back constructively) and teamwork (not going around the person)."
        },
        {
            "question": "For 'Why drones when you worked on milking robots?', the best frame is:",
            "options": [
                "You want a higher salary in a growing industry",
                "You are bored with agricultural robotics",
                "The same engineering challenges exist in a more demanding, higher-consequence environment",
                "You want to work on more visible technology"
            ],
            "correct": 2,
            "explanation": "Shows continuity of expertise and genuine engineering motivation — not just job-hopping."
        },
        {
            "question": "When describing a production bug you found and fixed, what should you emphasize?",
            "options": [
                "How fast you fixed it",
                "That the bug was not your fault",
                "The debugging process, root cause analysis, and what you learned from it",
                "The complexity of the codebase that made it hard"
            ],
            "correct": 2,
            "explanation": "Interviewers want to see your debugging methodology and your ability to learn. Speed is secondary."
        },
        {
            "question": "The best question to ask the interviewer at the end is:",
            "options": [
                "How much does the position pay?",
                "What does the software stack look like — FC, companion computer, GCS split?",
                "How many vacation days do employees get?",
                "When can I expect a decision?"
            ],
            "correct": 1,
            "explanation": "Technical questions show you've done your research and are thinking like an engineer already on the team."
        }
    ]
}
