import pygame
from game.constants import SCREEN_WIDTH, SCREEN_HEIGHT, CAMERA_SMOOTH


class Camera:
    def __init__(self, width, height):
        self.offset_x = 0.0
        self.offset_y = 0.0
        self.width = width
        self.height = height

    def update(self, target_x, target_y):
        desired_x = target_x - SCREEN_WIDTH // 2
        desired_y = target_y - SCREEN_HEIGHT // 2
        self.offset_x += (desired_x - self.offset_x) * CAMERA_SMOOTH
        self.offset_y += (desired_y - self.offset_y) * CAMERA_SMOOTH
        # Clamp
        self.offset_x = max(0, min(self.offset_x, self.width - SCREEN_WIDTH))
        self.offset_y = max(0, min(self.offset_y, self.height - SCREEN_HEIGHT))

    def apply(self, x, y):
        return x - int(self.offset_x), y - int(self.offset_y)

    def apply_rect(self, rect):
        return rect.move(-int(self.offset_x), -int(self.offset_y))
