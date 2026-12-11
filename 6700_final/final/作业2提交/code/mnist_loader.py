# MNIST 二进制读取
# 参考: https://www.kaggle.com/code/hojjatk/read-mnist-dataset

import struct
from array import array
from os.path import join

import numpy as np


class MnistDataloader:
    """按 IDX 格式读取 MNIST 图像与标签。"""

    def __init__(
        self,
        training_images_filepath,
        training_labels_filepath,
        test_images_filepath,
        test_labels_filepath,
    ):
        self.training_images_filepath = training_images_filepath
        self.training_labels_filepath = training_labels_filepath
        self.test_images_filepath = test_images_filepath
        self.test_labels_filepath = test_labels_filepath

    def read_images_labels(self, images_filepath, labels_filepath):
        # 标签文件: magic=2049
        with open(labels_filepath, "rb") as file:
            magic, size = struct.unpack(">II", file.read(8))
            if magic != 2049:
                raise ValueError(f"标签 magic 错误, 期望 2049, 实际 {magic}")
            labels = array("B", file.read())

        # 图像文件: magic=2051, 28x28 灰度图
        with open(images_filepath, "rb") as file:
            magic, size, rows, cols = struct.unpack(">IIII", file.read(16))
            if magic != 2051:
                raise ValueError(f"图像 magic 错误, 期望 2051, 实际 {magic}")
            image_data = array("B", file.read())

        images = []
        for i in range(size):
            img = np.array(image_data[i * rows * cols : (i + 1) * rows * cols])
            images.append(img.reshape(rows, cols))

        return images, labels

    def load_data(self):
        x_train, y_train = self.read_images_labels(
            self.training_images_filepath, self.training_labels_filepath
        )
        x_test, y_test = self.read_images_labels(
            self.test_images_filepath, self.test_labels_filepath
        )
        return (x_train, y_train), (x_test, y_test)


def default_filepaths(data_dir):
    """返回本地 data 目录下四份 IDX 文件路径。"""
    return {
        "training_images_filepath": join(data_dir, "train-images-idx3-ubyte"),
        "training_labels_filepath": join(data_dir, "train-labels-idx1-ubyte"),
        "test_images_filepath": join(data_dir, "t10k-images-idx3-ubyte"),
        "test_labels_filepath": join(data_dir, "t10k-labels-idx1-ubyte"),
    }


def load_mnist_arrays(data_dir):
    """读入 MNIST，并转成 float32 / int64 数组。"""
    paths = default_filepaths(data_dir)
    loader = MnistDataloader(**paths)
    (x_train, y_train), (x_test, y_test) = loader.load_data()

    x_train = np.asarray(x_train, dtype=np.float32) / 255.0
    x_test = np.asarray(x_test, dtype=np.float32) / 255.0
    y_train = np.asarray(y_train, dtype=np.int64)
    y_test = np.asarray(y_test, dtype=np.int64)
    return (x_train, y_train), (x_test, y_test)
