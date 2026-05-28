#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rclpy
from rclpy.node import Node
from puppy_control_msgs.srv import SetRunActionName

class PuppyArmController(Node):
    def __init__(self):
        super().__init__('puppy_arm_controller')
        self.client = self.create_client(SetRunActionName, '/puppy_control/runActionGroup')
        
        while not self.client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Service not available, waiting...')
        
        self.send_request()

    def send_request(self):
        request = SetRunActionName.Request()
        request.name = 'arm_test.d6a'
        
        if hasattr(request, 'blocking'):
            request.blocking = True  
        
        self.get_logger().info(f'Sending request: {request}')
        future = self.client.call_async(request)
        future.add_done_callback(self.response_callback)

    def response_callback(self, future):
        try:
            response = future.result()
            self.get_logger().info(
                f'Service call succeeded. Success: {response.success}'
                f', Message: {response.message if hasattr(response, "message") else "None"}'
            )
        except Exception as e:
            self.get_logger().error(f'Service call failed: {str(e)}')
        finally:
            rclpy.shutdown()

def main(args=None):
    rclpy.init(args=args)
    controller = PuppyArmController()
    rclpy.spin(controller)
    controller.destroy_node()

if __name__ == "__main__":
    main()
