import base64
import io
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


class CaptchaService:
    """
    验证码模块服务层
    """

    @classmethod
    async def create_captcha_image_service(cls) -> list[str, int]:
        try:
            # 创建空白图像
            image = Image.new('RGB', (160, 60), color='#EAEAEA')

            # 创建绘图对象
            draw = ImageDraw.Draw(image)

            # 尝试设置字体 - 使用相对路径
            font_path = Path(__file__).parent.parent.parent / 'assets' / 'font' / 'Arial.ttf'

            if font_path.exists():
                font = ImageFont.truetype(str(font_path), size=30)
            else:
                # 如果字体文件不存在，使用默认字体
                font = ImageFont.load_default()

            # 生成两个0-9之间的随机整数
            num1 = random.randint(0, 9)
            num2 = random.randint(0, 9)
            # 从运算符列表中随机选择一个
            operational_character_list = ['+', '-', '*']
            operational_character = random.choice(operational_character_list)
            # 根据选择的运算符进行计算
            if operational_character == '+':
                result = num1 + num2
            elif operational_character == '-':
                result = num1 - num2
            else:
                result = num1 * num2
            # 绘制文本
            text = f'{num1} {operational_character} {num2} = ?'
            draw.text((25, 15), text, fill='blue', font=font)

            # 将图像数据保存到内存中
            buffer = io.BytesIO()
            image.save(buffer, format='PNG')

            # 将图像数据转换为base64字符串
            base64_string = base64.b64encode(buffer.getvalue()).decode()

            return [base64_string, result]
        except Exception as e:
            # 如果发生错误，生成一个简单的图像作为备选方案
            print(f"Captcha generation error: {e}")

            # 创建一个简单的图像
            image = Image.new('RGB', (160, 60), color='#EAEAEA')
            draw = ImageDraw.Draw(image)

            # 使用默认字体
            font = ImageFont.load_default()

            # 生成简单内容
            num1 = random.randint(0, 9)
            num2 = random.randint(0, 9)
            result = num1 + num2
            text = f'{num1}+{num2}=?'
            draw.text((40, 20), text, fill='red', font=font)

            # 将图像数据保存到内存中
            buffer = io.BytesIO()
            image.save(buffer, format='PNG')

            # 将图像数据转换为base64字符串
            base64_string = base64.b64encode(buffer.getvalue()).decode()

            return [base64_string, result]
