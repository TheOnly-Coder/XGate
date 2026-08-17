#!/usr/bin/env python3
"""XGate - A 2D Top-Down Maze Shooter"""

import sys
import os
import math
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
from pygame.locals import *

from game.constants import *
from game.player import Player
from game.enemy import Enemy
from game.bullet import Bullet
from game.switch_door import Switch, Door
from game.camera import Camera
from game.save_load import save_game, load_game, has_save, delete_save
from game.settings import load_settings, save_settings as save_settings_file
from levels.level_data import ALL_LEVELS


# ─── Drawing helpers ─────────────────────────────────────────────────────────

def draw_outlined_circle(surface, color, pos, radius, outline_width=3):
    pygame.draw.circle(surface, color, pos, radius)
    pygame.draw.circle(surface, BLACK, pos, radius, outline_width)


def draw_x(surface, cx, cy, size, color, angle, outline_width=3):
    """Draw a spinning X with black outline."""
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    points = []
    for dx, dy in [(-1, -1), (1, 1), (1, -1), (-1, 1)]:
        rx = dx * size * cos_a - dy * size * sin_a + cx
        ry = dx * size * sin_a + dy * size * cos_a + cy
        points.append((rx, ry))
    # Draw thick X as two thick lines
    for i in (0, 1):
        p1 = points[i]
        p2 = points[i + 2]
        pygame.draw.line(surface, BLACK, p1, p2, size // 3 + outline_width * 2)
        pygame.draw.line(surface, color, p1, p2, size // 3)


def draw_bubble_text(surface, text, x, y, font, colors):
    """Draw text with bubble effect. colors is a list of (char_index, color) tuples or
    a dict mapping char_index -> color. Rest is white with black outline."""
    total_w = font.size(text)[0]
    cx = x - total_w // 2
    for i, ch in enumerate(text):
        color = colors.get(i, WHITE)
        # Black outline
        for ox, oy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, -1), (-1, 1), (1, 1)]:
            shadow = font.render(ch, True, BLACK)
            surface.blit(shadow, (cx + ox, y + oy))
        char_surf = font.render(ch, True, color)
        surface.blit(char_surf, (cx, y))
        cx += font.size(ch)[0]


def draw_crosshair(surface, mx, my):
    """Draw the custom crosshair: 4 disconnected lines + red center dot."""
    gap = 8
    length = 14
    thickness = 2
    # Top vertical
    pygame.draw.line(surface, WHITE, (mx, my - gap - length), (mx, my - gap), thickness)
    # Bottom vertical
    pygame.draw.line(surface, WHITE, (mx, my + gap), (mx, my + gap + length), thickness)
    # Left horizontal
    pygame.draw.line(surface, WHITE, (mx - gap - length, my), (mx - gap, my), thickness)
    # Right horizontal
    pygame.draw.line(surface, WHITE, (mx + gap, my), (mx + gap + length, my), thickness)
    # Center red dot
    pygame.draw.circle(surface, RED, (mx, my), 3)
    pygame.draw.circle(surface, BLACK, (mx, my), 3, 1)


def draw_button(surface, rect, text, font, hover=False, base_color=DARK_GRAY, hover_color=GRAY):
    color = hover_color if hover else base_color
    pygame.draw.rect(surface, color, rect, border_radius=8)
    pygame.draw.rect(surface, WHITE, rect, 2, border_radius=8)
    txt = font.render(text, True, WHITE)
    tx = rect.centerx - txt.get_width() // 2
    ty = rect.centery - txt.get_height() // 2
    surface.blit(txt, (tx, ty))
    return rect


def point_in_rect(pos, rect):
    return rect.collidepoint(pos)


# ─── Menu State ───────────────────────────────────────────────────────────────

class XGateGame:
    def __init__(self):
        pygame.init()
        self.settings = load_settings()
        if self.settings["fullscreen"]:
            self.screen = pygame.display.set_mode((0, 0), FULLSCREEN)
            info = pygame.display.Info()
            self.sw = info.current_w
            self.sh = info.current_h
        else:
            self.sw = self.settings["window_width"]
            self.sh = self.settings["window_height"]
            self.screen = pygame.display.set_mode((self.sw, self.sh))
        pygame.display.set_caption("XGate")
        self.clock = pygame.time.Clock()

        # Fonts - try multiple fallbacks for cross-platform support
        def get_font(size, bold=False):
            for name in ["Arial", "DejaVu Sans", "FreeSans", "Liberation Sans", None]:
                try:
                    f = pygame.font.SysFont(name, size, bold=bold)
                    if f:
                        return f
                except Exception:
                    continue
            return pygame.font.Font(None, size)

        self.font_title = get_font(72, bold=True)
        self.font_large = get_font(42, bold=True)
        self.font_medium = get_font(28)
        self.font_small = get_font(20)
        self.font_tiny = get_font(16)

        # State
        self.state = "menu"  # menu, settings, playing, paused, game_over, level_complete, win
        self.menu_angle = 0.0
        self.running = True
        self.current_level_idx = 0

        # Game objects
        self.player = None
        self.enemies = []
        self.bullets = []
        self.switches = []
        self.doors = []
        self.walls = []
        self.camera = None
        self.level_exit = None
        self.score = 0
        self.mouse_held = False

    # ── Level loading ──────────────────────────────────────────────────────
    def load_level(self, level_idx, save_data=None):
        level = ALL_LEVELS[level_idx]
        self.current_level_idx = level_idx
        self.walls = []
        self.switches = []
        self.doors = []
        self.enemies = []
        self.bullets = []

        # Parse tile grid
        tiles = level["tiles"]
        for row_i, row in enumerate(tiles):
            for col_i, cell in enumerate(row):
                if cell == 1:
                    self.walls.append(pygame.Rect(
                        col_i * TILE_SIZE, row_i * TILE_SIZE,
                        TILE_SIZE, TILE_SIZE
                    ))

        # Player
        px, py = level["player_spawn"]
        px = px * TILE_SIZE + TILE_SIZE // 2
        py = py * TILE_SIZE + TILE_SIZE // 2
        self.player = Player(px, py)

        # Exit
        ex, ey = level["exit_pos"]
        self.level_exit = pygame.Rect(
            ex * TILE_SIZE, ey * TILE_SIZE, TILE_SIZE, TILE_SIZE
        )

        # Switches
        for s in level["switches"]:
            sx, sy = s["pos"]
            sx = sx * TILE_SIZE + TILE_SIZE // 2
            sy = sy * TILE_SIZE + TILE_SIZE // 2
            self.switches.append(Switch(sx, sy, s["door_id"]))

        # Doors
        for d in level["doors"]:
            gx, gy = d["grid"]
            self.doors.append(Door(gx, gy, d["door_id"]))

        # Enemies
        for e in level["enemies"]:
            ex, ey = e["pos"]
            ex = ex * TILE_SIZE + TILE_SIZE // 2
            ey = ey * TILE_SIZE + TILE_SIZE // 2
            self.enemies.append(Enemy(ex, ey, e.get("type", "basic")))

        # Camera
        gw = level["grid_width"] * TILE_SIZE
        gh = level["grid_height"] * TILE_SIZE
        self.camera = Camera(gw, gh)

        # Restore save
        if save_data:
            self.player.load_save_data(save_data["player"])
            for i, ed in enumerate(save_data.get("enemies", [])):
                if i < len(self.enemies):
                    self.enemies[i].load_save_data(ed)
            for i, sd in enumerate(save_data.get("switches", [])):
                if i < len(self.switches):
                    self.switches[i].load_save_data(sd)
            for i, dd in enumerate(save_data.get("doors", [])):
                if i < len(self.doors):
                    self.doors[i].load_save_data(dd)
            self.score = save_data.get("score", 0)

    def get_save_data(self):
        return {
            "level": self.current_level_idx,
            "player": self.player.get_save_data(),
            "enemies": [e.get_save_data() for e in self.enemies],
            "switches": [s.get_save_data() for s in self.switches],
            "doors": [d.get_save_data() for d in self.doors],
            "score": self.score,
        }

    # ── Events ─────────────────────────────────────────────────────────────
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                self.running = False
                return

            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    if self.state == "playing":
                        self.state = "paused"
                        pygame.mouse.set_visible(True)
                        pygame.event.set_grab(False)
                    elif self.state == "paused":
                        self.state = "playing"
                        pygame.mouse.set_visible(False)
                        pygame.event.set_grab(True)
                    elif self.state in ("settings", "game_over", "win"):
                        self.state = "menu"

            if self.state == "menu":
                self._handle_menu_event(event)
            elif self.state == "settings":
                self._handle_settings_event(event)
            elif self.state == "playing":
                self._handle_game_event(event)
            elif self.state == "paused":
                self._handle_pause_event(event)
            elif self.state == "game_over":
                self._handle_gameover_event(event)
            elif self.state == "level_complete":
                self._handle_level_complete_event(event)
            elif self.state == "win":
                pass  # ESC handled above

    def _handle_menu_event(self, event):
        if event.type == MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if point_in_rect((mx, my), self.btn_new):
                self.score = 0
                self.load_level(0)
                self.state = "playing"
                pygame.mouse.set_visible(False)
                pygame.event.set_grab(True)
            elif point_in_rect((mx, my), self.btn_load):
                data = load_game()
                if data:
                    self.load_level(data["level"], data)
                    self.state = "playing"
                    pygame.mouse.set_visible(False)
                    pygame.event.set_grab(True)
            elif point_in_rect((mx, my), self.btn_settings):
                self.state = "settings"

    def _handle_settings_event(self, event):
        if event.type == MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if hasattr(self, 'set_btn_fullscreen') and point_in_rect((mx, my), self.set_btn_fullscreen):
                self.settings["fullscreen"] = not self.settings["fullscreen"]
                save_settings_file(self.settings)
                self._apply_display_mode()
            elif hasattr(self, 'set_btn_windowed') and point_in_rect((mx, my), self.set_btn_windowed):
                self.settings["fullscreen"] = False
                save_settings_file(self.settings)
                self._apply_display_mode()
            elif hasattr(self, 'set_btn_back') and point_in_rect((mx, my), self.set_btn_back):
                self.state = "menu"

    def _apply_display_mode(self):
        if self.settings["fullscreen"]:
            self.screen = pygame.display.set_mode((0, 0), FULLSCREEN)
            info = pygame.display.Info()
            self.sw = info.current_w
            self.sh = info.current_h
        else:
            self.sw = self.settings["window_width"]
            self.sh = self.settings["window_height"]
            self.screen = pygame.display.set_mode((self.sw, self.sh))

    def _handle_game_event(self, event):
        if event.type == MOUSEBUTTONDOWN and event.button == 1:
            self.mouse_held = True
            self._shoot()
        elif event.type == MOUSEBUTTONUP and event.button == 1:
            self.mouse_held = False
        elif event.type == KEYDOWN:
            if event.key == K_F5:
                save_game(self.get_save_data())

    def _handle_pause_event(self, event):
        if event.type == MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if hasattr(self, 'pause_btn_resume') and point_in_rect((mx, my), self.pause_btn_resume):
                self.state = "playing"
                pygame.mouse.set_visible(False)
                pygame.event.set_grab(True)
            elif hasattr(self, 'pause_btn_save') and point_in_rect((mx, my), self.pause_btn_save):
                save_game(self.get_save_data())
            elif hasattr(self, 'pause_btn_quit') and point_in_rect((mx, my), self.pause_btn_quit):
                self.state = "menu"

    def _handle_gameover_event(self, event):
        if event.type == MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if hasattr(self, 'go_btn_retry') and point_in_rect((mx, my), self.go_btn_retry):
                self.load_level(self.current_level_idx)
                self.state = "playing"
                pygame.mouse.set_visible(False)
                pygame.event.set_grab(True)
            elif hasattr(self, 'go_btn_menu') and point_in_rect((mx, my), self.go_btn_menu):
                self.state = "menu"

    def _handle_level_complete_event(self, event):
        if event.type == MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if hasattr(self, 'lc_btn_next') and point_in_rect((mx, my), self.lc_btn_next):
                next_idx = self.current_level_idx + 1
                if next_idx < len(ALL_LEVELS):
                    self.load_level(next_idx)
                    self.state = "playing"
                    pygame.mouse.set_visible(False)
                    pygame.event.set_grab(True)
                else:
                    self.state = "win"
            elif hasattr(self, 'lc_btn_menu') and point_in_rect((mx, my), self.lc_btn_menu):
                self.state = "menu"

    def _shoot(self):
        if not self.player or self.player.hp <= 0:
            return
        mx, my = pygame.mouse.get_pos()
        # Convert screen mouse to world coords
        world_mx = mx + self.camera.offset_x
        world_my = my + self.camera.offset_y
        self.bullets.append(Bullet(self.player.x, self.player.y, world_mx, world_my))

    # ── Update ─────────────────────────────────────────────────────────────
    def update(self):
        if self.state == "menu":
            self.menu_angle += 0.02
        elif self.state == "playing":
            self._update_game()

    def _update_game(self):
        keys = pygame.key.get_pressed()

        # Player
        self.player.update(keys, self.walls, self.doors)

        # Camera
        self.camera.update(self.player.x, self.player.y)

        # Switches
        for s in self.switches:
            if s.check_player(self.player):
                for d in self.doors:
                    d.try_open(s.door_id)

        # Enemies
        for e in self.enemies:
            if e.alive:
                e.update(self.player.x, self.player.y, self.walls, self.doors)
                # Contact damage
                dist = math.hypot(e.x - self.player.x, e.y - self.player.y)
                if dist < e.radius + self.player.radius and e.can_damage_player():
                    if self.player.take_damage(e.damage):
                        e.contact_cd = ENEMY_CONTACT_COOLDOWN

        # Bullets
        for b in self.bullets:
            if b.alive:
                b.update(self.walls, self.doors)
                if b.alive:
                    for e in self.enemies:
                        if b.hits_enemy(e):
                            killed = e.take_damage(b.damage)
                            b.alive = False
                            if killed:
                                self.score += e.score_value
                            break
        self.bullets = [b for b in self.bullets if b.alive]

        # Auto-fire while held
        if self.mouse_held:
            if not hasattr(self, '_fire_timer'):
                self._fire_timer = 0
            self._fire_timer += 1
            if self._fire_timer % 12 == 0:
                self._shoot()

        # Check exit
        if self.level_exit:
            prect = pygame.Rect(
                self.player.x - self.player.radius,
                self.player.y - self.player.radius,
                self.player.radius * 2,
                self.player.radius * 2
            )
            if prect.colliderect(self.level_exit):
                if self.current_level_idx + 1 < len(ALL_LEVELS):
                    self.state = "level_complete"
                    pygame.mouse.set_visible(True)
                    pygame.event.set_grab(False)
                else:
                    self.state = "win"
                    pygame.mouse.set_visible(True)
                    pygame.event.set_grab(False)

        # Game over
        if self.player.hp <= 0:
            self.state = "game_over"
            pygame.mouse.set_visible(True)
            pygame.event.set_grab(False)

    # ── Draw ───────────────────────────────────────────────────────────────
    def draw(self):
        self.screen.fill(DARK_BLUE)

        if self.state == "menu":
            self._draw_menu()
        elif self.state == "settings":
            self._draw_settings()
        elif self.state == "playing":
            self._draw_game()
        elif self.state == "paused":
            self._draw_game()
            self._draw_pause_overlay()
        elif self.state == "game_over":
            self._draw_game()
            self._draw_gameover_overlay()
        elif self.state == "level_complete":
            self._draw_game()
            self._draw_level_complete_overlay()
        elif self.state == "win":
            self._draw_win_screen()

        pygame.display.flip()

    def _draw_menu(self):
        cx = self.sw // 2
        cy = self.sh // 2

        # Spinning X's decoration
        for i in range(5):
            angle = self.menu_angle + i * (2 * math.pi / 5)
            x_off = int(250 * math.cos(angle * 0.7 + i))
            y_off = int(100 * math.sin(angle + i * 1.3))
            draw_x(self.screen, cx + x_off, 80 + y_off, 25, BLUE, self.menu_angle * (1 + i * 0.3))

        # Title: X in blue, Gate in green (bubble text)
        title = "XGate"
        colors = {0: BLUE, 1: GREEN, 2: GREEN, 3: GREEN, 4: GREEN}
        draw_bubble_text(self.screen, title, cx, 160, self.font_title, colors)

        # Subtitle
        sub = self.font_small.render("A Top-Down Maze Shooter", True, LIGHT_GRAY)
        self.screen.blit(sub, (cx - sub.get_width() // 2, 245))

        # Buttons
        btn_w, btn_h = 220, 55
        btn_x = cx - btn_w // 2
        mx, my = pygame.mouse.get_pos()

        self.btn_new = pygame.Rect(btn_x, 310, btn_w, btn_h)
        self.btn_load = pygame.Rect(btn_x, 385, btn_w, btn_h)
        self.btn_settings = pygame.Rect(btn_x, 460, btn_w, btn_h)

        draw_button(self.screen, self.btn_new, "New Game", self.font_medium,
                     point_in_rect((mx, my), self.btn_new))
        load_color = (50, 50, 50) if not has_save() else None
        if load_color:
            draw_button(self.screen, self.btn_load, "Load Game", self.font_medium, False, load_color)
        else:
            draw_button(self.screen, self.btn_load, "Load Game", self.font_medium,
                         point_in_rect((mx, my), self.btn_load))
        draw_button(self.screen, self.btn_settings, "Settings", self.font_medium,
                     point_in_rect((mx, my), self.btn_settings))

        # Footer
        ver = self.font_tiny.render("XGate v1.0.0  |  TheOnly-Coder", True, (80, 80, 80))
        self.screen.blit(ver, (cx - ver.get_width() // 2, self.sh - 40))

    def _draw_settings(self):
        cx = self.sw // 2
        mx, my = pygame.mouse.get_pos()

        title = self.font_large.render("Settings", True, WHITE)
        self.screen.blit(title, (cx - title.get_width() // 2, 60))

        # Display mode
        dm_label = self.font_medium.render("Display Mode:", True, LIGHT_GRAY)
        self.screen.blit(dm_label, (cx - 200, 150))

        btn_w, btn_h = 180, 50
        self.set_btn_fullscreen = pygame.Rect(cx - 190, 200, btn_w, btn_h)
        self.set_btn_windowed = pygame.Rect(cx + 10, 200, btn_w, btn_h)

        fs_color = GREEN if self.settings["fullscreen"] else DARK_GRAY
        wd_color = GREEN if not self.settings["fullscreen"] else DARK_GRAY
        draw_button(self.screen, self.set_btn_fullscreen, "Fullscreen", self.font_medium,
                     point_in_rect((mx, my), self.set_btn_fullscreen), fs_color)
        draw_button(self.screen, self.set_btn_windowed, "Windowed", self.font_medium,
                     point_in_rect((mx, my), self.set_btn_windowed), wd_color)

        # Controls info
        ctrl_y = 300
        ctrl_title = self.font_medium.render("Controls:", True, LIGHT_GRAY)
        self.screen.blit(ctrl_title, (cx - 200, ctrl_y))

        controls = [
            "W/A/S/D  or  Arrow Keys  -  Move",
            "Mouse  -  Aim",
            "Left Click  -  Shoot (hold for auto-fire)",
            "F5  -  Quick Save",
            "ESC  -  Pause",
        ]
        for i, line in enumerate(controls):
            t = self.font_small.render(line, True, GRAY)
            self.screen.blit(t, (cx - 200, ctrl_y + 40 + i * 30))

        self.set_btn_back = pygame.Rect(cx - 90, self.sh - 100, 180, 50)
        draw_button(self.screen, self.set_btn_back, "Back", self.font_medium,
                     point_in_rect((mx, my), self.set_btn_back))

    def _draw_game(self):
        # Floor
        level = ALL_LEVELS[self.current_level_idx]
        gw = level["grid_width"] * TILE_SIZE
        gh = level["grid_height"] * TILE_SIZE

        # Draw floor tiles
        for row_i, row in enumerate(level["tiles"]):
            for col_i, cell in enumerate(row):
                wx = col_i * TILE_SIZE
                wy = row_i * TILE_SIZE
                sx, sy = self.camera.apply(wx, wy)
                # Skip off-screen
                if sx < -TILE_SIZE or sx > self.sw or sy < -TILE_SIZE or sy > self.sh:
                    continue
                if cell == 0:
                    pygame.draw.rect(self.screen, (30, 30, 35), (sx, sy, TILE_SIZE, TILE_SIZE))

        # Walls
        for wall in self.walls:
            sr = self.camera.apply_rect(wall)
            if sr.right < 0 or sr.left > self.sw or sr.bottom < 0 or sr.top > self.sh:
                continue
            pygame.draw.rect(self.screen, LIGHT_GRAY, sr)
            pygame.draw.rect(self.screen, BLACK, sr, WALL_THICKNESS)

        # Doors
        for d in self.doors:
            d.draw(self.screen, self.camera)

        # Switches
        for s in self.switches:
            s.draw(self.screen, self.camera)

        # Exit
        if self.level_exit:
            er = self.camera.apply_rect(self.level_exit)
            pygame.draw.rect(self.screen, (0, 200, 0), er)
            pygame.draw.rect(self.screen, BLACK, er, 2)
            # Draw EXIT text
            etxt = self.font_tiny.render("EXIT", True, WHITE)
            self.screen.blit(etxt, (er.centerx - etxt.get_width() // 2,
                                     er.centery - etxt.get_height() // 2))

        # Enemies
        for e in self.enemies:
            e.draw(self.screen, self.camera)

        # Bullets
        for b in self.bullets:
            b.draw(self.screen, self.camera)

        # Player
        if self.player:
            self.player.draw(self.screen, self.camera)

        # HUD - HP bar
        self._draw_hud()

        # Crosshair
        if self.state == "playing":
            mx, my = pygame.mouse.get_pos()
            draw_crosshair(self.screen, mx, my)

    def _draw_hud(self):
        if not self.player:
            return
        # Player HP bar at bottom center
        bar_w = HP_BAR_WIDTH
        bar_h = HP_BAR_HEIGHT
        bar_x = self.sw // 2 - bar_w // 2
        bar_y = self.sh - 40

        pygame.draw.rect(self.screen, BLACK, (bar_x - 2, bar_y - 2, bar_w + 4, bar_h + 4))
        pygame.draw.rect(self.screen, (60, 60, 60), (bar_x, bar_y, bar_w, bar_h))
        hp_ratio = self.player.hp / self.player.max_hp
        hp_color = RED
        pygame.draw.rect(self.screen, hp_color, (bar_x, bar_y, int(bar_w * hp_ratio), bar_h))
        pygame.draw.rect(self.screen, WHITE, (bar_x - 2, bar_y - 2, bar_w + 4, bar_h + 4), 1)

        # HP text
        hp_txt = self.font_tiny.render(f"HP: {self.player.hp}/{self.player.max_hp}", True, WHITE)
        self.screen.blit(hp_txt, (bar_x + bar_w // 2 - hp_txt.get_width() // 2,
                                   bar_y + bar_h // 2 - hp_txt.get_height() // 2))

        # Score & Level name
        level = ALL_LEVELS[self.current_level_idx]
        name_txt = self.font_small.render(f"{level['name']}", True, WHITE)
        self.screen.blit(name_txt, (10, 10))
        score_txt = self.font_small.render(f"Score: {self.score}", True, YELLOW)
        self.screen.blit(score_txt, (10, 35))

    def _draw_pause_overlay(self):
        overlay = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))

        cx = self.sw // 2
        mx, my = pygame.mouse.get_pos()

        title = self.font_large.render("PAUSED", True, WHITE)
        self.screen.blit(title, (cx - title.get_width() // 2, 180))

        btn_w, btn_h = 220, 50
        self.pause_btn_resume = pygame.Rect(cx - btn_w // 2, 280, btn_w, btn_h)
        self.pause_btn_save = pygame.Rect(cx - btn_w // 2, 350, btn_w, btn_h)
        self.pause_btn_quit = pygame.Rect(cx - btn_w // 2, 420, btn_w, btn_h)

        draw_button(self.screen, self.pause_btn_resume, "Resume", self.font_medium,
                     point_in_rect((mx, my), self.pause_btn_resume))
        draw_button(self.screen, self.pause_btn_save, "Save Game", self.font_medium,
                     point_in_rect((mx, my), self.pause_btn_save))
        draw_button(self.screen, self.pause_btn_quit, "Quit to Menu", self.font_medium,
                     point_in_rect((mx, my), self.pause_btn_quit))

    def _draw_gameover_overlay(self):
        overlay = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        self.screen.blit(overlay, (0, 0))

        cx = self.sw // 2
        mx, my = pygame.mouse.get_pos()

        title = self.font_large.render("GAME OVER", True, RED)
        self.screen.blit(title, (cx - title.get_width() // 2, 200))

        score_txt = self.font_medium.render(f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_txt, (cx - score_txt.get_width() // 2, 270))

        btn_w, btn_h = 220, 50
        self.go_btn_retry = pygame.Rect(cx - btn_w // 2, 340, btn_w, btn_h)
        self.go_btn_menu = pygame.Rect(cx - btn_w // 2, 410, btn_w, btn_h)

        draw_button(self.screen, self.go_btn_retry, "Retry", self.font_medium,
                     point_in_rect((mx, my), self.go_btn_retry))
        draw_button(self.screen, self.go_btn_menu, "Main Menu", self.font_medium,
                     point_in_rect((mx, my), self.go_btn_menu))

    def _draw_level_complete_overlay(self):
        overlay = pygame.Surface((self.sw, self.sh), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))

        cx = self.sw // 2
        mx, my = pygame.mouse.get_pos()

        level = ALL_LEVELS[self.current_level_idx]
        title = self.font_large.render(f"{level['name']} Complete!", True, GREEN)
        self.screen.blit(title, (cx - title.get_width() // 2, 200))

        score_txt = self.font_medium.render(f"Score: {self.score}", True, YELLOW)
        self.screen.blit(score_txt, (cx - score_txt.get_width() // 2, 270))

        btn_w, btn_h = 220, 50
        self.lc_btn_next = pygame.Rect(cx - btn_w // 2, 340, btn_w, btn_h)
        self.lc_btn_menu = pygame.Rect(cx - btn_w // 2, 410, btn_w, btn_h)

        next_label = "Next Level" if self.current_level_idx + 1 < len(ALL_LEVELS) else "Finish"
        draw_button(self.screen, self.lc_btn_next, next_label, self.font_medium,
                     point_in_rect((mx, my), self.lc_btn_next))
        draw_button(self.screen, self.lc_btn_menu, "Main Menu", self.font_medium,
                     point_in_rect((mx, my), self.lc_btn_menu))

    def _draw_win_screen(self):
        cx = self.sw // 2
        cy = self.sh // 2

        # Spinning X's
        for i in range(8):
            angle = self.menu_angle + i * (2 * math.pi / 8)
            x_off = int(300 * math.cos(angle))
            y_off = int(200 * math.sin(angle))
            draw_x(self.screen, cx + x_off, cy + y_off, 30, BLUE, self.menu_angle * (1 + i * 0.2))

        title = self.font_large.render("YOU WIN!", True, GREEN)
        self.screen.blit(title, (cx - title.get_width() // 2, cy - 80))

        score_txt = self.font_medium.render(f"Final Score: {self.score}", True, YELLOW)
        self.screen.blit(score_txt, (cx - score_txt.get_width() // 2, cy))

        msg = self.font_small.render("Thanks for playing XGate!", True, LIGHT_GRAY)
        self.screen.blit(msg, (cx - msg.get_width() // 2, cy + 50))

        esc_txt = self.font_small.render("Press ESC to return to menu", True, GRAY)
        self.screen.blit(esc_txt, (cx - esc_txt.get_width() // 2, cy + 120))

    # ── Main loop ──────────────────────────────────────────────────────────
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = XGateGame()
    game.run()
