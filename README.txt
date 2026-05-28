================================================================================
                    PuppyPi Robot Dog - Code Overview
================================================================================

This project contains the core software stack for the PuppyPi robot dog,
a biomimetic quadruped robot built on ROS2 (Robot Operating System 2).
The software controls an 8-DOF (degrees of freedom) walking robot with an
optional 2-DOF robotic arm, integrating locomotion, perception, and
human-robot interaction capabilities.

================================================================================
1. PROJECT STRUCTURE
================================================================================

  driver/
    puppy_control/         -- Main robot locomotion & behavior control
    puppy_control_msgs/    -- Custom ROS2 message/service definitions for puppy
    ros_robot_controller/  -- Low-level STM32 board communication node
    ros_robot_controller_msgs/ -- ROS2 messages for hardware control
    sdk/                   -- Shared SDK library (IK, camera, sensors, etc.)

  expression_recognition/  -- AI-based facial expression recognition pipeline

  README.txt               -- This file

================================================================================
2. PACKAGE DETAILS
================================================================================

2.1 driver/puppy_control/ -- Puppy Locomotion & Behavior Control
----------------------------------------------------------------

  This is the main control package for the robot dog. It provides:

  * puppy_control/puppy.py (Main Node):
    - PUPPY class: the central ROS2 node running at 100Hz
    - Configurable Poses: Stand, LieDown, LookDown (10/20/30 degrees),
      StandLow, each with roll/pitch/yaw/height/x_shift/stance parameters
    - Gait Types: Fast, Slow, MarkTime (stepping in place), and AutoGait
      (dynamically adjusting gait parameters based on velocity)
    - Supports 4 gait patterns: Trot, Amble, Walk
    - subcribes to multiple velocity command topics:
        /puppy_control/velocity         -- Velocity commands
        /puppy_control/velocity_move    -- Direct move commands
        /puppy_control/velocity/autogait -- Auto-adjusting gait commands
        /cmd_vel                        -- Standard ROS navigation velocity
        /cmd_vel_nav                    -- Navigation-scaled velocity
    - Services provided:
        /puppy_control/set_running      -- Start/stop the robot
        /puppy_control/go_home          -- Return to home (Stand) pose
        /puppy_control/set_self_balancing -- Enable/disable IMU self-balancing
        /puppy_control/runActionGroup   -- Trigger pre-recorded action groups
        /puppy_control/set_mark_time    -- Enable stepping-in-place mode
    - MPU6050 (IMU) class: reads IMU data via ROS topic for self-balancing
      using a second-order complementary filter for pitch/roll estimation
    - Publishes leg coordinates (Polygon) and joint states (JointState)
    - Built-in Expression -> Action mapping:
        Happy    -> Move forward
        Fearful  -> Move backward
        Surprised -> Trigger buzzer
        Other    -> Stop

  * puppy_control/puppynew_new.py:
    Extended version of puppy.py with additional functionality, including
    expression-based action mapping natively integrated into the control loop.

  * puppy_control/action_group_control.py:
    Action Group Runner. Plays pre-recorded motion files (.d6a / .d6ac)
    stored in the ActionGroups/ directory. Two modes:
      1) Uses the vendor's native action_group_control module (C library)
         for real-time servo playback
      2) JSON stub fallback for API compatibility when the vendor module
         is unavailable
    Supports synchronous (wait=True) and asynchronous (wait=False) execution.

  * puppy_control/arm_test.py:
    Test module for the 2-DOF robotic arm, including position control and
    interaction with arm servos.

  * ActionGroups/:
    Contains 40+ pre-recorded motion files for various performances:
      - Basic: stand, sit, lie_down, bow, stretch
      - Locomotion: moonwalk, spacewalk, up_stairs (2cm/3.5cm)
      - Sports: boxing, kick_ball (left/right), push-up, press-up, jump
      - Interactive: shake_hands, wave, nod, shake_head, look_down
      - Utility: grab, clamping, place, pee

  * config/puppy_params.yaml: YAML configuration for puppy control parameters.

  * launch/puppy_control.launch.py: Launch file to start the puppy_control node.

2.2 driver/puppy_control_msgs/ -- Custom ROS2 Messages
--------------------------------------------------------
  * msg/Gait.msg    -- Gait configuration (overlap_time, swing_time, clearance)
  * msg/Pose.msg    -- Pose parameters (roll, pitch, yaw, height, stance, etc.)
  * msg/Velocity.msg -- Velocity command (x, y, yaw_rate)
  * msg/SetServo.msg -- Individual servo control command
  * srv/SetRunActionName.srv -- Service to trigger an action group by name
  * srv/SetFloat64.srv / SetFloat64List.srv / SetInt64.srv -- Parameter services

2.3 driver/ros_robot_controller/ -- Low-Level Hardware Interface
------------------------------------------------------------------
  This package bridges ROS2 with the STM32 microcontroller board via
  serial communication.

  * ros_robot_controller_node.py (RosRobotController):
    The main ROS2 node that handles all hardware I/O:
    - Reads sensor data: IMU (accelerometer + gyroscope), buttons, gamepad,
      SBUS (RC receiver), battery voltage
    - Controls actuators: PWM servos, bus servos, DC motors, LEDs, buzzer,
      OLED display, RGB LEDs
    - Provides services for reading bus/PWM servo states (position, offset,
      voltage, temperature, angle limits, torque state)
    - Runs a dedicated publisher thread for sensor data streaming

  * ros_robot_controller_sdk.py (Board):
    Low-level SDK for STM32 communication:
    - Serial protocol: 0xAA 0x55 LENGTH FUNCTION DATA CHECKSUM (CRC8)
    - Functions: SYS (battery), LED, BUZZER, MOTOR, PWM_SERVO, BUS_SERVO,
      KEY, IMU, GAMEPAD, SBUS, OLED, RGB
    - Thread-safe queue-based data parsing
    - Auto-reconnection on serial errors

  * scripts/:
    - 99-ttyACM0.rules -- udev rule for USB serial device permissions
    - create_udev_rules.sh -- Script to set up udev rules

2.4 driver/ros_robot_controller_msgs/ -- Hardware Message Definitions
----------------------------------------------------------------------
  * msg: BusServoState, PWMServoState, MotorState, MotorsState, LedState,
    BuzzerState, ButtonState, ButtonStatus, OLEDState, RGBState, RGBsState,
    Sbus, ServoPosition, ServosPosition, SetBusServoState, SetPWMServoState,
    GetBusServoCmd, GetPWMServoCmd
  * srv: GetBusServoState, GetPWMServoState

2.5 driver/sdk/ -- Shared SDK Library
---------------------------------------
  Utility modules shared across packages:

  * InverseKinematics.py (IK):
    2-DOF robotic arm inverse kinematics. Given (X, Y, Z) end-effector
    coordinates, calculates theta (base joint) and beta (elbow joint) angles
    using the law of cosines. Supports configurable link lengths.

  * ArmMoveIK.py (ArmIK):
    Converts IK angles to servo PWM pulse values. Provides high-level
    setPitchRangeMoving() to command the arm to a target position with
    specified movement duration.

  * PID.py (PID):
    Standard PID controller implementation with integral windup guard,
    configurable gains (Kp, Ki, Kd), and sample time control. Used for
    servo position regulation and motor control.

  * Camera.py (Camera):
    USB camera wrapper using OpenCV. Runs capture in a background thread
    for non-blocking frame acquisition. Supports auto-reconnection on
    disconnection.

  * common.py:
    Utility functions: color definitions, YAML file I/O, distance
    calculation, bounding box center calculation, image format conversion
    (BGR8 to JPEG), coordinate remapping, contour analysis, 2D vector
    angle calculation, affine transform utilities, quaternion-Euler
    conversions, and homogeneous transformation matrix operations
    (using transforms3d).

  * apriltag.py:
    Python wrapper for the AprilTag C library. Detects AprilTag visual
    fiducial markers in images and computes 3D pose (position + orientation)
    of detected tags. Supports tag families like tag36h11.

  * asr.py (ASR):
    I2C-based speech recognition module interface. Manages voice command
    entries (up to 50), recognition modes (continuous/password/button),
    and real-time result polling.

  * sonar.py (Sonar):
    I2C ultrasonic distance sensor driver. Provides distance readings
    (in mm), RGB LED control (color mode + breathing mode) for visual
    feedback.

  * fps.py (FPS):
    FPS (frames per second) calculator with exponential smoothing for
    stable FPS display on camera feeds.

  * led.py / button.py / dot_matrix_sensor.py / MP3.py / Misc.py:
    Additional sensor and actuator drivers for the robot's peripherals.

  * yaml_handle.py:
    YAML configuration file reading/writing utilities.

  * objloader_simple.py:
    Simple OBJ 3D model loader, useful for visualization.

================================================================================
3. EXPRESSION RECOGNITION
================================================================================

3.1 expression_recognition/ -- AI Expression Detection Pipeline
-----------------------------------------------------------------
  This package implements real-time facial expression recognition using
  a deep learning model (ONNX format).

  * expression_node.py (ExpressionNode):
    - Loads an ONNX model (best2.onnx) for facial expression detection
    - Subscribes to ROS camera image topic (/image_raw)
    - Preprocesses images: resize to 640x640, BGR to RGB, normalize to [0,1]
    - Runs ONNX inference and parses YOLO-style output [x1,y1,x2,y2,conf,cls]
    - Publishes detected expression label to /expression topic
    - Recognizes 7 expressions: Angry, Disgusted, Fearful, Happy, Neutral,
      Sad, Surprised
    - Configurable: model path, input size, confidence threshold,
      computation provider (CPU/CUDA/etc.)
    - Fallback: runs on a test image if no camera feed is available

  * action_mapper_node.py:
    Maps detected expressions to robot behaviors:
      Happy    -> Move forward (x=0.1) and trigger "wave" action
      Fearful  -> Move backward (x=-0.1) and trigger "bow" action
      Surprised -> Stop + buzzer alert
      Sad/Neutral/Angry/Disgusted -> Stop
    Includes cooldown mechanism to prevent repeated triggers.

  * launch/expression_pipeline.launch.py:
    Launches both expression_node and action_mapper_node together.
    Note: requires a separate camera node to publish images.

  * models/:
    - best2.onnx     -- Trained ONNX expression recognition model
    - test.jpg       -- Test image for validation

================================================================================
4. SYSTEM ARCHITECTURE
================================================================================

  The system follows a ROS2 layered architecture:

  [Camera] --> [Expression Node] --(/expression)--> [Action Mapper]
                                                       |
  [Gamepad] --> [RosRobotController Node]             |
       |                    |                         |
       v                    v                         v
  [STM32 Board] <--serial-- [Board SDK]    [Puppy Control Node]
       |                         ^                    |
       v                         |                    v
  [Servos/Motors/LEDs/IMU]      [Hw I/O]       [Kinematics + Gait Engine]
                                                   |
                                              [Action Groups (.d6a/.d6ac)]

  Key ROS2 Topics (Inputs):
    /cmd_vel                    -- Standard Twist velocity commands
    /cmd_vel_nav                -- Navigation velocity commands
    /puppy_control/velocity     -- Puppy-specific velocity
    /puppy_control/pose         -- Direct pose configuration
    /puppy_control/gait         -- Gait parameter configuration
    /puppy_control/gait/pc      -- PC-side gait + velocity control
    /expression                 -- Detected expression label (String)

  Key ROS2 Topics (Outputs):
    /puppy_control/legs_coord   -- 4 leg foot coordinates (Polygon)
    /joint_states               -- Joint states for visualization
    /ros_robot_controller/imu_raw -- Raw IMU data

  Key ROS2 Services:
    /puppy_control/set_running       -- Start/stop locomotion
    /puppy_control/go_home           -- Return to home pose
    /puppy_control/set_self_balancing -- Toggle IMU-based balancing
    /puppy_control/runActionGroup    -- Execute action group
    /puppy_control/set_mark_time     -- Stepping in place

================================================================================
5. HOW TO RUN
================================================================================

  1) Start the hardware controller:
     ros2 launch ros_robot_controller ros_robot_controller.launch.py

  2) Start the puppy locomotion node:
     ros2 launch puppy_control puppy_control.launch.py

  3) (Optional) Start expression recognition:
     ros2 launch expression_recognition expression_pipeline.launch.py

  4) Control the robot:
     - Via gamepad (handled by ros_robot_controller)
     - Via ROS2 topic: ros2 topic pub /puppy_control/velocity ...
     - Via ROS2 topic: ros2 topic pub /cmd_vel ...
     - Via action groups: ros2 service call /puppy_control/runActionGroup ...

================================================================================
6. DEPENDENCIES
================================================================================

  * ROS2 Humble (or compatible)
  * Python 3.10+
  * NumPy, OpenCV (cv2), ONNX Runtime
  * transforms3d, PyYAML, pyserial, smbus/smbus2
  * Hiwonder vendor libraries:
    - puppypi_control (servo_controller, puppy_kinematics, action_group_control)
    - pwm_servo_control

================================================================================
7. AUTHOR / LICENSE
================================================================================

  Author: Hiwonder / Summer
  This software is part of the PuppyPi robot dog platform.