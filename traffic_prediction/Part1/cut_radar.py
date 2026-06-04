from PIL import Image
import os


class CenterCropper:
    def __init__(self, input_folder, output_folder, scale=0.5):
        """
        初始化裁剪器
        :param input_folder: 输入图像文件夹路径
        :param output_folder: 输出图像文件夹路径
        :param scale: 裁剪比例（0~1），例如 0.5 表示中心区域的一半
        """
        if not (0 < scale <= 1):
            raise ValueError("裁剪比例 scale 应该在 0 到 1 之间")
        self.input_folder = input_folder
        self.output_folder = output_folder
        self.scale = scale

    def crop_center(self, image):
        """按比例裁剪图像中心"""
        w, h = image.size
        new_w = int(w * self.scale)
        new_h = int(h * self.scale)

        left = (w - new_w) // 2
        top = (h - new_h) // 2
        right = left + new_w
        bottom = top + new_h

        return image.crop((left, top, right, bottom))

    def process_image(self, img_path, save_path):
        """处理单张图像并保存"""
        try:
            img = Image.open(img_path)
            cropped = self.crop_center(img)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            cropped.save(save_path)
            print(f"Saved: {save_path}")
        except Exception as e:
            print(f"Error processing {img_path}: {e}")

    def process_all_images(self):
        """批量处理整个文件夹下的图像"""
        for root, _, files in os.walk(self.input_folder):
            for file in files:
                if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff')):
                    img_path = os.path.join(root, file)
                    rel_path = os.path.relpath(root, self.input_folder)
                    save_dir = os.path.join(self.output_folder, rel_path)
                    save_path = os.path.join(save_dir, file)
                    self.process_image(img_path, save_path)

