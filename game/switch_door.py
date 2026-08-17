import pygame
from game.constants import (
    TILE_SIZE, SWITCH_RADIUS, DOOR_COLOR, BLACK, GREEN,
    GRAY, DARK_GRAY, WALL_THICKNESS
)


class Switch:
    def __init__(self, x, y, door_id):
        self.x = x
        self.y = y
        self.door_id = door_id
        self.activated = False
        self.radius = SWITCH_RADIUS
        self.pulse = 0

    def check_player(self, player):
        if not self.activated:
            dist = pygame.math.Vector2(self.x - player.x, self.y - player.y).length()
            if dist < player.radius + self.radius + 8:
                self.activated = True
                return True
        return False

    def draw(self, surface, camera):
        sx, sy = camera.apply(self.x, self.y)
        tile_rect = pygame.Rect(sx - TILE_SIZE // 2, sy - TILE_SIZE // 2, TILE_SIZE, TILE_SIZE)
        pygame.draw.rect(surface, GRAY, tile_rect)
        pygame.draw.rect(surface, BLACK, tile_rect, WALL_THICKNESS)

        self.pulse = (self.pulse + 2) % 360
        if not self.activated:
            pulse_r = self.radius + int(3 * abs(pygame.math.Vector2(1, 0).rotate(self.pulse).x))
            color = GREEN
        else:
            pulse_r = self.radius
            color = (0, 100, 0)

        pygame.draw.circle(surface, color, (int(sx), int(sy)), pulse_r)
        pygame.draw.circle(surface, BLACK, (int(sx), int(sy)), pulse_r, 2)

    def get_save_data(self):
        return {"activated": self.activated}

    def load_save_data(self, data):
        self.activated = data["activated"]


class Door:
    def __init__(self, grid_x, grid_y, door_id, orientation="h"):
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.door_id = door_id
        self.orientation = orientation
        self.open = False
        self.open_anim = 0.0
        if orientation == "h":
            self.rect = pygame.Rect(grid_x * TILE_SIZE, grid_y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
        else:
            self.rect = pygame.Rect(grid_x * TILE_SIZE, grid_y * TILE_SIZE, TILE_SIZE, TILE_SIZE)

    def try_open(self, door_id):
        if self.door_id == door_id:
            self.open = True
            return True
        return False

    def draw(self, surface, camera):
        if self.open:
            return
        sr = camera.apply_rect(self.rect)
        pygame.draw.rect(surface, DOOR_COLOR, sr)
        pygame.draw.rect(surface, (40, 40, 40), sr, 2)

    def get_save_data(self):
        return {"open": self.open}

    def load_save_data(self, data):
        self.open = data["open"]
