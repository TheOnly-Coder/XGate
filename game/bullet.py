import pygame
import math
from game.constants import (
    BULLET_SPEED, BULLET_RADIUS, BULLET_DAMAGE, BULLET_COLOR, BLACK
)


class Bullet:
    def __init__(self, x, y, target_x, target_y):
        self.x = float(x)
        self.y = float(y)
        self.radius = BULLET_RADIUS
        self.damage = BULLET_DAMAGE
        self.alive = True
        angle = math.atan2(target_y - y, target_x - x)
        self.vx = math.cos(angle) * BULLET_SPEED
        self.vy = math.sin(angle) * BULLET_SPEED

    def update(self, walls, doors):
        self.x += self.vx
        self.y += self.vy
        # Check wall collision
        rect = pygame.Rect(self.x - self.radius, self.y - self.radius,
                           self.radius * 2, self.radius * 2)
        for wall in walls:
            if rect.colliderect(wall):
                self.alive = False
                return
        for door in doors:
            if not door.open and rect.colliderect(door.rect):
                self.alive = False
                return

    def draw(self, surface, camera):
        if not self.alive:
            return
        sx, sy = camera.apply(self.x, self.y)
        pygame.draw.circle(surface, BULLET_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surface, BLACK, (int(sx), int(sy)), self.radius, 2)

    def hits_enemy(self, enemy):
        if not enemy.alive:
            return False
        dist = math.hypot(self.x - enemy.x, self.y - enemy.y)
        return dist < self.radius + enemy.radius
