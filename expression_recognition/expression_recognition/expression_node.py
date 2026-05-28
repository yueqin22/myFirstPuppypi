#!/usr/bin/env python3
import time
import cv2
import numpy as np
import onnxruntime as ort
import rclpy
from rclpy.node import Node
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from std_msgs.msg import String
from ament_index_python.packages import get_package_share_directory
import os


class ExpressionNode(Node):
    """
    Runs ONNX expression detection on incoming images and publishes the label.
    Assumes YOLO-style output: (1, N, 6) -> [x1, y1, x2, y2, conf, cls].
    """
    def __init__(self):
        super().__init__('expression_node')
        self.bridge = CvBridge()

        pkg_share = get_package_share_directory('expression_recognition')
        default_model = os.path.join(pkg_share, 'models', 'best2.onnx')

        self.labels = self.declare_parameter(
            'labels',
            ['Angry', 'Disgusted', 'Fearful', 'Happy', 'Neutral', 'Sad', 'Surprised']
        ).value
        self.model_path = self.declare_parameter('model_path', default_model).value
        self.input_size = int(self.declare_parameter('input_size', 640).value)
        self.score_thresh = float(self.declare_parameter('score_thresh', 0.35).value)
        self.provider = self.declare_parameter('provider', 'CPUExecutionProvider').value
        self.camera_topic = self.declare_parameter('camera_topic', 'image_raw').value
        self.enable_test_image = bool(self.declare_parameter('enable_test_image', True).value)
        self.test_image_path = self.declare_parameter(
            'test_image_path',
            os.path.join(pkg_share, 'models', 'test.jpg')
        ).value

        self.session = ort.InferenceSession(self.model_path, providers=[self.provider])
        self.input_name = self.session.get_inputs()[0].name

        self.sub = self.create_subscription(Image, self.camera_topic, self.image_cb, 10)
        self.pub = self.create_publisher(String, '/expression', 10)

        self.log_interval = 1.0
        self.last_log_time = time.time()
        self.seen_image = False
        self.test_ran = False
        # Fallback: if摄像头还没图像，定时跑一次本地测试图。
        self.create_timer(1.0, self.try_test_image)

        self.warned_shape = False
        self.get_logger().info(
            f'Loaded model: {self.model_path} provider={self.provider} labels={len(self.labels)}'
        )

    def preprocess(self, img: np.ndarray) -> np.ndarray:
        # 标准化与通道顺序：BGR->RGB，归一化并转为 NCHW。
        img_resized = cv2.resize(img, (self.input_size, self.input_size))
        img_rgb = cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)
        img_norm = img_rgb.astype(np.float32) / 255.0
        img_chw = np.transpose(img_norm, (2, 0, 1))
        return np.expand_dims(img_chw, axis=0)

    def parse_outputs(self, outputs) -> int:
        # 选择置信度最高且超过阈值的类别索引。
        preds = outputs[0]
        if preds.ndim == 3:
            preds = preds[0]
        if preds is None or preds.size == 0:
            return -1
        # Expect columns: x1, y1, x2, y2, conf, cls
        if preds.shape[1] < 6 and not self.warned_shape:
            self.get_logger().warn(f'Unexpected output shape {preds.shape}')
            self.warned_shape = True
            return -1

        best_cls = -1
        best_score = 0.0
        for det in preds:
            conf = det[4]
            cls_id = int(det[5])
            if conf < self.score_thresh:
                continue
            if conf > best_score:
                best_score = conf
                best_cls = cls_id
        return best_cls

    def image_cb(self, msg: Image):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as exc:
            self.get_logger().error(f'cv_bridge failed: {exc}')
            return

        input_tensor = self.preprocess(cv_image)
        outputs = self.session.run(None, {self.input_name: input_tensor})

        cls_id = self.parse_outputs(outputs)
        if 0 <= cls_id < len(self.labels):
            label = self.labels[cls_id]
            self.pub.publish(String(data=label))
            # Always print the detected expression to terminal for visibility.
            self.get_logger().info(f'Expression: {label}')
            self.last_log_time = time.time()

    def try_test_image(self):
        """If no camera image received and test image is enabled, run once on test.jpg."""
        if self.test_ran or not self.enable_test_image:
            return
        if self.seen_image:
            self.test_ran = True
            return
        if not os.path.exists(self.test_image_path):
            self.get_logger().warn(f'Test image not found: {self.test_image_path}')
            self.test_ran = True
            return
        img = cv2.imread(self.test_image_path)
        if img is None:
            self.get_logger().warn(f'Failed to load test image: {self.test_image_path}')
            self.test_ran = True
            return
        self.get_logger().info(f'Running test image: {self.test_image_path}')
        input_tensor = self.preprocess(img)
        outputs = self.session.run(None, {self.input_name: input_tensor})
        cls_id = self.parse_outputs(outputs)
        if 0 <= cls_id < len(self.labels):
            label = self.labels[cls_id]
            self.pub.publish(String(data=label))
            self.get_logger().info(f'Test Expression: {label}')
        else:
            self.get_logger().info('Test Expression: none detected')
        self.test_ran = True


def main(args=None):
    rclpy.init(args=args)
    node = ExpressionNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

