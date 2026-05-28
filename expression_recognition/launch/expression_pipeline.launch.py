import os
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    pkg_share = get_package_share_directory('expression_recognition')
    model_path = os.path.join(pkg_share, 'models', 'best2.onnx')

    expression = Node(
        package='expression_recognition',
        executable='expression_node',
        name='expression_node',
        output='screen',
        parameters=[{
            'model_path': model_path,
            'input_size': 640,
            'score_thresh': 0.35,
            'provider': 'CPUExecutionProvider',
            'camera_topic': 'image_raw',
        }],
    )

    mapper = Node(
        package='expression_recognition',
        executable='expression_action_mapper',
        name='expression_action_mapper',
        output='screen',
        parameters=[{
            # Adjust mapping to your action groups if they differ.
            'cooldown_sec': 1.0,
        }],
    )

    return LaunchDescription([
        # Start your camera separately (e.g., ros2 launch peripherals usb_cam.launch.py)
        expression,
        mapper,
    ])


