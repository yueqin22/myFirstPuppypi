from launch import LaunchDescription
from launch.actions import ExecuteProcess, RegisterEventHandler, TimerAction
from launch.event_handlers import OnProcessStart
from launch_ros.actions import Node

def generate_launch_description():
    # Define the main control node(定义主控制节点)
    puppy_control_node = Node(
        package='puppy_control',
        executable='puppy_control',
        name='puppy',
        output='screen',
        parameters=[
            {'joint_state_pub_topic': 'true'},
            {'joint_state_controller_pub_topic': 'true'},
        ],
    )

    # Define the test node to start with a delay(定义要延迟启动的测试节点)
    arm_test_node = Node(
        package='puppy_control', 
        executable='puppy_arm_test',
        name='arm_test',
        output='screen'
    )

    delayed_arm_test = TimerAction(
        period=3.0,
        actions=[arm_test_node]
    )

    return LaunchDescription([
        puppy_control_node,
        delayed_arm_test
    ])
