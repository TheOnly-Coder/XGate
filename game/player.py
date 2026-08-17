import pygame
import math
from game.constants import (
    PLAYER_RADIUS, PLAYER_COLOR, BLACK, PLAYER_ACCEL,
    PLAYER_FRICTION, PLAYER_MAX_SPEED, PLAYER_MAX_HP, TILE_SIZE
)


class Player:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.radius = PLAYER_RADIUS
        self.hp = PLAYER_MAX_HP
        self.max_hp = PLAYER_MAX_HP
        self.contact_damage_cd = 0

    def update(self, keys, walls, doors):
        ax, ay = 0.0, 0.0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            ay -= PLAYER_ACCEL
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            ay += PLAYER_ACCEL
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            ax -= PLAYER_ACCEL
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            ax += PLAYER_ACCEL

        # Normalize diagonal
        if ax != 0 and ay != 0:
            ax *= 0.7071
            ay *= 0.7071

        self.vx = (self.vx + ax) * PLAYER_FRICTION
        self.vy = (self.vy + ay) * PLAYER_FRICTION

        # Speed cap
        speed = math.hypot(self.vx, self.vy)
        if speed > PLAYER_MAX_SPEED:
            self.vx = (self.vx / speed) * PLAYER_MAX_SPEED
            self.vy = (self.vy / speed) * PLAYER_MAX_SPEED

        # Stop tiny movement
        if abs(self.vx) < 0.05:
            self.vx = 0
        if abs(self.vy) < 0.05:
            self.vy = 0

        # Move X then check
        self.x += self.vx
        self._collide_x(walls, doors)
        # Move Y then check
        self.y += self.vy
        self._collide_y(walls, doors)

        if self.contact_damage_cd > 0:
            self.contact_damage_cd -= 1

    def _get_rect(self):
        return pygame.Rect(
            self.x - self.radius, self.y - self.radius,
            self.radius * 2, self.radius * 2
        )

    def _collide_x(self, walls, doors):
        rect = self._get_rect()
        for wall in walls:
            if rect.colliderect(wall):
                if self.vx > 0:
                    self.x = wall.left - self.radius
                elif self.vx < 0:
                    self.x = wall.right + self.radius
                self.vx = 0
                rect = self._get_rect()
        for door in doors:
            if not door.open and rect.colliderect(door.rect):
                if self.vx > 0:
                    self.x = door.rect.left - self.radius
                elif self.vx < 0:
                    self.x = door.rect.right + self.radius
                self.vx = 0
                rect = self._get_rect()

    def _collide_y(self, walls, doors):
        rect = self._get_rect()
        for wall in walls:
            if rect.colliderect(wall):
                if self.vy > 0:
                    self.y = wall.top - self.radius
                elif self.vy < 0:
                    self.y = wall.bottom + self.radius
                self.vy = 0
                rect = self._get_rect()
        for door in doors:
            if not door.open and rect.colliderect(door.rect):
                if self.vy > 0:
                    self.y = door.rect.top - self.radius
                elif self.vy < 0:
                    self.y = door.rect.bottom + self.radius
                self.vy = 0
                rect = self._get_rect()

    def take_damage(self, amount):
        if self.contact_damage_cd <= 0:
            self.hp -= amount
            self.contact_damage_cd = 30
            if self.hp < 0:
                self.hp = 0
            return True
        return False

    def draw(self, surface, camera):
        sx, sy = camera.apply(self.x, self.y)
        pygame.draw.circle(surface, PLAYER_COLOR, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surface, BLACK, (int(sx), int(sy)), self.radius, 3)

    def get_save_data(self):
        return {
            "x": self.x,
            "y": self.y,
            "vx": self.vx,
            "vy": self.vy,
            "hp": self.hp
        }

    def load_save_data(self, data):
        self.x = data["x"]
        self.y = data["y"]
        self.vx = data.get("vx", 0)
        self.vy = data.get("vy", 0)
        self.hp = data["hp"]
