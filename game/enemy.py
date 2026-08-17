import pygame
import math
import random
from game.constants import (
    ENEMY_RADIUS, ENEMY_SPEED, ENEMY_HP, ENEMY_DAMAGE,
    ENEMY_CONTACT_COOLDOWN, BLACK, GREEN, BRIGHT_GREEN, RED, TILE_SIZE
)


class Enemy:
    def __init__(self, x, y, enemy_type="basic"):
        self.x = float(x)
        self.y = float(y)
        self.radius = ENEMY_RADIUS
        self.enemy_type = enemy_type
        self.contact_cd = 0

        if enemy_type == "basic":
            self.hp = ENEMY_HP
            self.max_hp = ENEMY_HP
            self.speed = ENEMY_SPEED
            self.color = (180, 50, 50)
            self.damage = ENEMY_DAMAGE
            self.score_value = 100
        elif enemy_type == "fast":
            self.hp = 30
            self.max_hp = 30
            self.speed = ENEMY_SPEED * 1.8
            self.color = (200, 100, 0)
            self.damage = 8
            self.score_value = 150
        elif enemy_type == "tank":
            self.hp = 120
            self.max_hp = 120
            self.speed = ENEMY_SPEED * 0.6
            self.color = (100, 0, 100)
            self.damage = 20
            self.radius = 20
            self.score_value = 250

        # Patrol
        self.patrol_angle = random.uniform(0, 2 * math.pi)
        self.patrol_timer = 0
        self.chase_range = 250
        self.alive = True

    def update(self, player_x, player_y, walls, doors):
        if not self.alive:
            return

        if self.contact_cd > 0:
            self.contact_cd -= 1

        dx = player_x - self.x
        dy = player_y - self.y
        dist = math.hypot(dx, dy)

        if dist < self.chase_range and dist > 0:
            # Chase player
            move_x = (dx / dist) * self.speed
            move_y = (dy / dist) * self.speed
        else:
            # Patrol
            self.patrol_timer += 1
            if self.patrol_timer > 120:
                self.patrol_angle = random.uniform(0, 2 * math.pi)
                self.patrol_timer = 0
            move_x = math.cos(self.patrol_angle) * self.speed * 0.5
            move_y = math.sin(self.patrol_angle) * self.speed * 0.5

        self.x += move_x
        self._collide(walls, doors, move_x, 0)
        self.y += move_y
        self._collide(walls, doors, 0, move_y)

    def _get_rect(self):
        return pygame.Rect(
            self.x - self.radius, self.y - self.radius,
            self.radius * 2, self.radius * 2
        )

    def _collide(self, walls, doors, mx, my):
        rect = self._get_rect()
        for wall in walls:
            if rect.colliderect(wall):
                if mx > 0:
                    self.x = wall.left - self.radius
                elif mx < 0:
                    self.x = wall.right + self.radius
                elif my > 0:
                    self.y = wall.top - self.radius
                elif my < 0:
                    self.y = wall.bottom + self.radius
                rect = self._get_rect()
        for door in doors:
            if not door.open and rect.colliderect(door.rect):
                if mx > 0:
                    self.x = door.rect.left - self.radius
                elif mx < 0:
                    self.x = door.rect.right + self.radius
                elif my > 0:
                    self.y = door.rect.top - self.radius
                elif my < 0:
                    self.y = door.rect.bottom + self.radius
                rect = self._get_rect()

    def take_damage(self, amount):
        self.hp -= amount
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            return True
        return False

    def can_damage_player(self):
        return self.contact_cd <= 0

    def draw(self, surface, camera):
        if not self.alive:
            return
        sx, sy = camera.apply(self.x, self.y)
        pygame.draw.circle(surface, self.color, (int(sx), int(sy)), self.radius)
        pygame.draw.circle(surface, BLACK, (int(sx), int(sy)), self.radius, 3)

        # Draw eyes
        eye_offset = self.radius // 3
        pygame.draw.circle(surface, (255, 255, 255), (int(sx - eye_offset), int(sy - eye_offset // 2)), 3)
        pygame.draw.circle(surface, (255, 255, 255), (int(sx + eye_offset), int(sy - eye_offset // 2)), 3)
        pygame.draw.circle(surface, BLACK, (int(sx - eye_offset), int(sy - eye_offset // 2)), 1)
        pygame.draw.circle(surface, BLACK, (int(sx + eye_offset), int(sy - eye_offset // 2)), 1)

        # HP bar above head
        bar_width = self.radius * 2 + 4
        bar_height = 5
        bar_x = int(sx - bar_width // 2)
        bar_y = int(sy - self.radius - 12)
        pygame.draw.rect(surface, BLACK, (bar_x - 1, bar_y - 1, bar_width + 2, bar_height + 2))
        pygame.draw.rect(surface, (60, 60, 60), (bar_x, bar_y, bar_width, bar_height))
        hp_ratio = self.hp / self.max_hp
        hp_color = GREEN if hp_ratio > 0.5 else (255, 165, 0) if hp_ratio > 0.25 else RED
        pygame.draw.rect(surface, hp_color, (bar_x, bar_y, int(bar_width * hp_ratio), bar_height))

    def get_save_data(self):
        return {
            "x": self.x, "y": self.y,
            "type": self.enemy_type,
            "hp": self.hp, "alive": self.alive
        }

    def load_save_data(self, data):
        self.x = data["x"]
        self.y = data["y"]
        self.hp = data["hp"]
        self.alive = data["alive"]
