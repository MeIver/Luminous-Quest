"""
Luminous Quest - 发光收集冒险游戏
一款使用 Pygame 基本绘图功能实现的精美 2D 收集与躲避游戏
"""

import pygame
import math
import random
from enum import Enum
from typing import List, Tuple

pygame.init()

SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

COLORS = {
    'player_core': (255, 255, 255),
    'player_glow': (100, 200, 255),
    'player_outer': (50, 150, 255),
    'star_core': (255, 255, 200),
    'star_glow': (255, 215, 0),
    'enemy_core': (30, 0, 50),
    'enemy_smoke': (50, 20, 80),
    'bg_dark': (10, 10, 40),
    'bg_light': (40, 20, 80),
    'text_shadow': (0, 0, 0),
    'text_main': (255, 255, 255),
    'particle_trail': (100, 200, 255),
    'particle_explosion': (255, 215, 0),
}

PLAYER_SPEED = 5
PLAYER_RADIUS = 20
PLAYER_LIVES = 3
INVINCIBLE_TIME = 90
KNOCKBACK_DISTANCE = 100

STAR_BASE_RADIUS = 15
STAR_PULSE_SPEED = 0.1
STAR_PULSE_AMOUNT = 5
STAR_SCORE = 10

ENEMY_SPEED = 1.5
ENEMY_RADIUS = 25
ENEMY_RANDOM_FACTOR = 0.3

PARTICLE_LIFETIME = 30
TRAIL_PARTICLE_CHANCE = 0.5
EXPLOSION_PARTICLE_COUNT = 15

SPAWN_MARGIN = 50
INITIAL_STAR_SPAWN_INTERVAL = 2000
MIN_STAR_SPAWN_INTERVAL = 800
INITIAL_ENEMY_SPAWN_INTERVAL = 4000
MIN_ENEMY_SPAWN_INTERVAL = 1500
SPAWN_DECREASE_RATE = 0.995


class GameState(Enum):
    TITLE = 1
    PLAYING = 2
    GAME_OVER = 3


class Particle:
    """粒子类 - 用于拖尾和爆炸效果"""
    
    def __init__(self, x: float, y: float, color: Tuple[int, int, int], 
                 size: float = 5, lifetime: int = PARTICLE_LIFETIME,
                 velocity: Tuple[float, float] = (0, 0)):
        self.x = x
        self.y = y
        self.color = color
        self.size = size
        self.max_size = size
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.vx, self.vy = velocity
        self.active = True
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.lifetime -= 1
        
        if self.lifetime <= 0:
            self.active = False
        
        life_ratio = self.lifetime / self.max_lifetime
        self.size = self.max_size * life_ratio
    
    def draw(self, surface: pygame.Surface):
        if not self.active or self.size < 1:
            return
        
        alpha = int(255 * (self.lifetime / self.max_lifetime))
        particle_surface = pygame.Surface((int(self.size * 4), int(self.size * 4)), pygame.SRCALPHA)
        
        for i in range(3):
            radius = max(1, int(self.size * (1 - i * 0.3)))
            color_with_alpha = (*self.color, int(alpha * (1 - i * 0.3)))
            pygame.draw.circle(particle_surface, color_with_alpha, 
                             (int(self.size * 2), int(self.size * 2)), radius)
        
        surface.blit(particle_surface, 
                    (int(self.x - self.size * 2), int(self.y - self.size * 2)))


class Player:
    """玩家类 - 发光球体，带光晕和拖尾效果"""
    
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.radius = PLAYER_RADIUS
        self.lives = PLAYER_LIVES
        self.score = 0
        self.invincible = False
        self.invincible_timer = 0
        self.flash_timer = 0
        self.visible = True
        self.trail_particles: List[Particle] = []
        self.last_x = x
        self.last_y = y
    
    def update(self, keys_pressed: pygame.key.ScancodeWrapper, 
               screen_width: int, screen_height: int):
        dx, dy = 0, 0
        
        if keys_pressed[pygame.K_w] or keys_pressed[pygame.K_UP]:
            dy -= PLAYER_SPEED
        if keys_pressed[pygame.K_s] or keys_pressed[pygame.K_DOWN]:
            dy += PLAYER_SPEED
        if keys_pressed[pygame.K_a] or keys_pressed[pygame.K_LEFT]:
            dx -= PLAYER_SPEED
        if keys_pressed[pygame.K_d] or keys_pressed[pygame.K_RIGHT]:
            dx += PLAYER_SPEED
        
        if dx != 0 and dy != 0:
            dx *= 0.707
            dy *= 0.707
        
        self.last_x = self.x
        self.last_y = self.y
        self.x += dx
        self.y += dy
        
        self.x = max(self.radius, min(screen_width - self.radius, self.x))
        self.y = max(self.radius, min(screen_height - self.radius, self.y))
        
        if abs(self.x - self.last_x) > 0.5 or abs(self.y - self.last_y) > 0.5:
            if random.random() < TRAIL_PARTICLE_CHANCE:
                self.trail_particles.append(
                    Particle(self.last_x, self.last_y, COLORS['particle_trail'],
                            size=8, lifetime=20, velocity=(0, 0))
                )
        
        for particle in self.trail_particles:
            particle.update()
        self.trail_particles = [p for p in self.trail_particles if p.active]
        
        if self.invincible:
            self.invincible_timer -= 1
            self.flash_timer += 1
            
            if self.flash_timer % 10 < 5:
                self.visible = True
            else:
                self.visible = False
            
            if self.invincible_timer <= 0:
                self.invincible = False
                self.visible = True
    
    def take_damage(self) -> bool:
        if self.invincible:
            return False
        
        self.lives -= 1
        self.invincible = True
        self.invincible_timer = INVINCIBLE_TIME
        return True
    
    def draw(self, surface: pygame.Surface):
        for particle in self.trail_particles:
            particle.draw(surface)
        
        if not self.visible:
            return
        
        glow_surface = pygame.Surface((self.radius * 6, self.radius * 6), pygame.SRCALPHA)
        center = self.radius * 3
        
        for i in range(5, 0, -1):
            radius = self.radius + i * 8
            alpha = int(30 * (1 - i / 6))
            color = (*COLORS['player_outer'], alpha)
            pygame.draw.circle(glow_surface, color, (center, center), radius)
        
        pygame.draw.circle(glow_surface, (*COLORS['player_glow'], 100), 
                          (center, center), self.radius + 5)
        pygame.draw.circle(glow_surface, (*COLORS['player_glow'], 150), 
                          (center, center), self.radius)
        pygame.draw.circle(glow_surface, (*COLORS['player_core'], 200), 
                          (center, center), self.radius - 5)
        pygame.draw.circle(glow_surface, COLORS['player_core'], 
                          (center, center), self.radius // 2)
        
        surface.blit(glow_surface, 
                    (int(self.x - center), int(self.y - center)))
    
    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)


class EnergyStar:
    """能量星类 - 脉动动画和金色光晕"""
    
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.base_radius = STAR_BASE_RADIUS
        self.radius = self.base_radius
        self.pulse_phase = random.uniform(0, math.pi * 2)
        self.collected = False
        self.explosion_particles: List[Particle] = []
        self.target_x = x
        self.target_y = y
        self.moving_to_target = False
        self.move_speed = 3
    
    def update(self) -> List[Particle]:
        self.pulse_phase += STAR_PULSE_SPEED
        self.radius = self.base_radius + math.sin(self.pulse_phase) * STAR_PULSE_AMOUNT
        
        if self.moving_to_target:
            dx = self.target_x - self.x
            dy = self.target_y - self.y
            distance = math.sqrt(dx * dx + dy * dy)
            
            if distance > self.move_speed:
                self.x += (dx / distance) * self.move_speed
                self.y += (dy / distance) * self.move_speed
            else:
                self.x = self.target_x
                self.y = self.target_y
                self.moving_to_target = False
        
        particles_to_return = []
        for particle in self.explosion_particles:
            particle.update()
            if particle.active:
                particles_to_return.append(particle)
        
        return particles_to_return
    
    def create_explosion(self) -> List[Particle]:
        particles = []
        for _ in range(EXPLOSION_PARTICLE_COUNT):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 6)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            particles.append(
                Particle(self.x, self.y, COLORS['particle_explosion'],
                        size=random.uniform(3, 8), lifetime=25,
                        velocity=(vx, vy))
            )
        return particles
    
    def draw(self, surface: pygame.Surface):
        if self.collected:
            return
        
        glow_surface = pygame.Surface((int(self.radius * 8), int(self.radius * 8)), pygame.SRCALPHA)
        center = int(self.radius * 4)
        
        pulse_alpha = int(150 + 50 * math.sin(self.pulse_phase))
        
        for i in range(4, 0, -1):
            radius = int(self.radius + i * 6)
            alpha = int(pulse_alpha * (1 - i / 5) * 0.5)
            color = (*COLORS['star_glow'], alpha)
            pygame.draw.circle(glow_surface, color, (center, center), radius)
        
        pygame.draw.circle(glow_surface, (*COLORS['star_glow'], pulse_alpha), 
                          (center, center), int(self.radius))
        pygame.draw.circle(glow_surface, (*COLORS['star_core'], 255), 
                          (center, center), int(self.radius * 0.6))
        
        num_rays = 4
        for i in range(num_rays):
            angle = self.pulse_phase + i * (math.pi / 2)
            ray_length = self.radius * 1.5
            end_x = center + math.cos(angle) * ray_length
            end_y = center + math.sin(angle) * ray_length
            pygame.draw.line(glow_surface, (*COLORS['star_core'], 150),
                           (center, center), (int(end_x), int(end_y)), 2)
        
        surface.blit(glow_surface, 
                    (int(self.x - center), int(self.y - center)))
    
    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)


class Enemy:
    """敌人类 - 暗影球体，带烟雾效果和闪烁"""
    
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.radius = ENEMY_RADIUS
        self.flicker_timer = 0
        self.flicker_offset = random.uniform(0, math.pi * 2)
        self.smoke_offsets = [(random.uniform(-10, 10), random.uniform(-10, 10)) 
                             for _ in range(8)]
        self.smoke_phase = random.uniform(0, math.pi * 2)
    
    def update(self, player_x: float, player_y: float):
        dx = player_x - self.x
        dy = player_y - self.y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance > 0:
            dx /= distance
            dy /= distance
            
            random_offset_x = random.uniform(-ENEMY_RANDOM_FACTOR, ENEMY_RANDOM_FACTOR)
            random_offset_y = random.uniform(-ENEMY_RANDOM_FACTOR, ENEMY_RANDOM_FACTOR)
            
            self.x += (dx + random_offset_x) * ENEMY_SPEED
            self.y += (dy + random_offset_y) * ENEMY_SPEED
        
        self.flicker_timer += 1
        self.smoke_phase += 0.05
        
        for i in range(len(self.smoke_offsets)):
            base_offset = 10
            self.smoke_offsets[i] = (
                math.sin(self.smoke_phase + i) * base_offset,
                math.cos(self.smoke_phase + i * 0.7) * base_offset
            )
    
    def draw(self, surface: pygame.Surface):
        flicker = 0.7 + 0.3 * math.sin(self.flicker_timer * 0.2 + self.flicker_offset)
        
        enemy_surface = pygame.Surface((self.radius * 6, self.radius * 6), pygame.SRCALPHA)
        center = self.radius * 3
        
        for i, (ox, oy) in enumerate(self.smoke_offsets):
            smoke_radius = self.radius * (0.6 + random.uniform(0, 0.4))
            smoke_alpha = int(40 * flicker * (1 - i / len(self.smoke_offsets)))
            smoke_color = (*COLORS['enemy_smoke'], smoke_alpha)
            pygame.draw.circle(enemy_surface, smoke_color,
                             (int(center + ox), int(center + oy)), int(smoke_radius))
        
        for i in range(3, 0, -1):
            radius = self.radius - i * 3
            if radius > 0:
                alpha = int(100 * flicker * (1 - i / 4))
                color = (*COLORS['enemy_core'], alpha)
                pygame.draw.circle(enemy_surface, color, (center, center), radius)
        
        pygame.draw.circle(enemy_surface, (*COLORS['enemy_core'], int(200 * flicker)), 
                          (center, center), int(self.radius * 0.7))
        pygame.draw.circle(enemy_surface, (10, 0, 20, int(255 * flicker)), 
                          (center, center), int(self.radius * 0.4))
        
        eye_offset = 8
        eye_radius = 4
        pygame.draw.circle(enemy_surface, (255, 50, 50, int(200 * flicker)),
                          (int(center - eye_offset), int(center - 3)), eye_radius)
        pygame.draw.circle(enemy_surface, (255, 50, 50, int(200 * flicker)),
                          (int(center + eye_offset), int(center - 3)), eye_radius)
        
        surface.blit(enemy_surface, 
                    (int(self.x - center), int(self.y - center)))
    
    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)


class BackgroundParticle:
    """背景粒子 - 模拟星空效果"""
    
    def __init__(self, screen_width: int, screen_height: int):
        self.x = random.uniform(0, screen_width)
        self.y = random.uniform(0, screen_height)
        self.size = random.uniform(1, 3)
        self.brightness = random.uniform(0.3, 1.0)
        self.twinkle_speed = random.uniform(0.02, 0.08)
        self.twinkle_phase = random.uniform(0, math.pi * 2)
        self.screen_width = screen_width
        self.screen_height = screen_height
    
    def update(self):
        self.twinkle_phase += self.twinkle_speed
        self.y += 0.2
        if self.y > self.screen_height:
            self.y = 0
            self.x = random.uniform(0, self.screen_width)
    
    def draw(self, surface: pygame.Surface):
        alpha = int(255 * self.brightness * (0.5 + 0.5 * math.sin(self.twinkle_phase)))
        color = (200, 200, 255, alpha)
        particle_surface = pygame.Surface((int(self.size * 4), int(self.size * 4)), pygame.SRCALPHA)
        pygame.draw.circle(particle_surface, color, 
                          (int(self.size * 2), int(self.size * 2)), int(self.size))
        surface.blit(particle_surface, (int(self.x - self.size * 2), int(self.y - self.size * 2)))


class GameStateManager:
    """游戏状态管理器"""
    
    def __init__(self):
        self.state = GameState.TITLE
        self.fade_alpha = 0
        self.fade_direction = 0
        self.fade_speed = 5
        self.target_state = None
    
    def change_state(self, new_state: GameState):
        if self.fade_direction == 0:
            self.target_state = new_state
            self.fade_direction = 1
            self.fade_alpha = 0
    
    def update(self):
        if self.fade_direction == 1:
            self.fade_alpha += self.fade_speed
            if self.fade_alpha >= 255:
                self.fade_alpha = 255
                self.state = self.target_state
                self.fade_direction = -1
        elif self.fade_direction == -1:
            self.fade_alpha -= self.fade_speed
            if self.fade_alpha <= 0:
                self.fade_alpha = 0
                self.fade_direction = 0
    
    def is_transitioning(self) -> bool:
        return self.fade_direction != 0


class Game:
    """主游戏类"""
    
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Luminous Quest - 发光收集冒险游戏")
        self.clock = pygame.time.Clock()
        self.running = True
        
        self.state_manager = GameStateManager()
        self.player = None
        self.energy_stars: List[EnergyStar] = []
        self.enemies: List[Enemy] = []
        self.particles: List[Particle] = []
        self.background_particles: List[BackgroundParticle] = []
        
        self.star_spawn_timer = 0
        self.enemy_spawn_timer = 0
        self.star_spawn_interval = INITIAL_STAR_SPAWN_INTERVAL
        self.enemy_spawn_interval = INITIAL_ENEMY_SPAWN_INTERVAL
        
        self.title_font = pygame.font.SysFont('simhei', 72)
        self.main_font = pygame.font.SysFont('simhei', 48)
        self.small_font = pygame.font.SysFont('simhei', 36)
        
        self.english_font = pygame.font.Font(None, 72)
        self.english_font_small = pygame.font.Font(None, 36)
        
        self.background_surface = None
        self.create_background()
        self.create_background_particles()
        
        self.title_animation_phase = 0
    
    def create_background(self):
        self.background_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        
        for y in range(SCREEN_HEIGHT):
            ratio = y / SCREEN_HEIGHT
            
            r = int(COLORS['bg_dark'][0] + (COLORS['bg_light'][0] - COLORS['bg_dark'][0]) * ratio)
            g = int(COLORS['bg_dark'][1] + (COLORS['bg_light'][1] - COLORS['bg_dark'][1]) * ratio)
            b = int(COLORS['bg_dark'][2] + (COLORS['bg_light'][2] - COLORS['bg_dark'][2]) * ratio)
            
            pygame.draw.line(self.background_surface, (r, g, b), 
                           (0, y), (SCREEN_WIDTH, y))
    
    def create_background_particles(self):
        self.background_particles = [BackgroundParticle(SCREEN_WIDTH, SCREEN_HEIGHT) 
                                    for _ in range(100)]
    
    def reset_game(self):
        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.energy_stars = []
        self.enemies = []
        self.particles = []
        self.star_spawn_timer = 0
        self.enemy_spawn_timer = 0
        self.star_spawn_interval = INITIAL_STAR_SPAWN_INTERVAL
        self.enemy_spawn_interval = INITIAL_ENEMY_SPAWN_INTERVAL
    
    def spawn_energy_star(self):
        edge = random.choice(['top', 'bottom', 'left', 'right'])
        
        if edge == 'top':
            x = random.uniform(SPAWN_MARGIN, SCREEN_WIDTH - SPAWN_MARGIN)
            y = -SPAWN_MARGIN
        elif edge == 'bottom':
            x = random.uniform(SPAWN_MARGIN, SCREEN_WIDTH - SPAWN_MARGIN)
            y = SCREEN_HEIGHT + SPAWN_MARGIN
        elif edge == 'left':
            x = -SPAWN_MARGIN
            y = random.uniform(SPAWN_MARGIN, SCREEN_HEIGHT - SPAWN_MARGIN)
        else:
            x = SCREEN_WIDTH + SPAWN_MARGIN
            y = random.uniform(SPAWN_MARGIN, SCREEN_HEIGHT - SPAWN_MARGIN)
        
        star = EnergyStar(x, y)
        star.target_x = random.uniform(100, SCREEN_WIDTH - 100)
        star.target_y = random.uniform(100, SCREEN_HEIGHT - 100)
        star.moving_to_target = True
        self.energy_stars.append(star)
    
    def spawn_enemy(self):
        edge = random.choice(['top', 'bottom', 'left', 'right'])
        
        if edge == 'top':
            x = random.uniform(SPAWN_MARGIN, SCREEN_WIDTH - SPAWN_MARGIN)
            y = -SPAWN_MARGIN
        elif edge == 'bottom':
            x = random.uniform(SPAWN_MARGIN, SCREEN_WIDTH - SPAWN_MARGIN)
            y = SCREEN_HEIGHT + SPAWN_MARGIN
        elif edge == 'left':
            x = -SPAWN_MARGIN
            y = random.uniform(SPAWN_MARGIN, SCREEN_HEIGHT - SPAWN_MARGIN)
        else:
            x = SCREEN_WIDTH + SPAWN_MARGIN
            y = random.uniform(SPAWN_MARGIN, SCREEN_HEIGHT - SPAWN_MARGIN)
        
        enemy = Enemy(x, y)
        self.enemies.append(enemy)
    
    def check_collisions(self):
        player_rect = self.player.get_rect()
        
        for star in self.energy_stars[:]:
            if not star.collected:
                star_rect = star.get_rect()
                if player_rect.colliderect(star_rect):
                    dist_x = self.player.x - star.x
                    dist_y = self.player.y - star.y
                    distance = math.sqrt(dist_x * dist_x + dist_y * dist_y)
                    
                    if distance < self.player.radius + star.radius:
                        star.collected = True
                        self.player.score += STAR_SCORE
                        explosion_particles = star.create_explosion()
                        self.particles.extend(explosion_particles)
        
        self.energy_stars = [s for s in self.energy_stars if not s.collected]
        
        for enemy in self.enemies:
            enemy_rect = enemy.get_rect()
            if player_rect.colliderect(enemy_rect):
                dist_x = self.player.x - enemy.x
                dist_y = self.player.y - enemy.y
                distance = math.sqrt(dist_x * dist_x + dist_y * dist_y)
                
                if distance < self.player.radius + enemy.radius:
                    if self.player.take_damage():
                        if distance > 0:
                            knockback_x = (dist_x / distance) * KNOCKBACK_DISTANCE
                            knockback_y = (dist_y / distance) * KNOCKBACK_DISTANCE
                            enemy.x -= knockback_x
                            enemy.y -= knockback_y
                        
                        if self.player.lives <= 0:
                            self.state_manager.change_state(GameState.GAME_OVER)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.KEYDOWN:
                if self.state_manager.state == GameState.TITLE:
                    if not self.state_manager.is_transitioning():
                        self.state_manager.change_state(GameState.PLAYING)
                        self.reset_game()
                
                elif self.state_manager.state == GameState.GAME_OVER:
                    if not self.state_manager.is_transitioning():
                        if event.key == pygame.K_SPACE:
                            self.state_manager.change_state(GameState.TITLE)
    
    def update(self, dt: int):
        self.state_manager.update()
        
        for particle in self.background_particles:
            particle.update()
        
        if self.state_manager.state == GameState.TITLE:
            self.title_animation_phase += 0.05
        
        elif self.state_manager.state == GameState.PLAYING:
            if not self.state_manager.is_transitioning():
                keys = pygame.key.get_pressed()
                self.player.update(keys, SCREEN_WIDTH, SCREEN_HEIGHT)
                
                self.star_spawn_timer += dt
                self.enemy_spawn_timer += dt
                
                if self.star_spawn_timer >= self.star_spawn_interval:
                    self.spawn_energy_star()
                    self.star_spawn_timer = 0
                    self.star_spawn_interval = max(MIN_STAR_SPAWN_INTERVAL, 
                                                  self.star_spawn_interval * SPAWN_DECREASE_RATE)
                
                if self.enemy_spawn_timer >= self.enemy_spawn_interval:
                    self.spawn_enemy()
                    self.enemy_spawn_timer = 0
                    self.enemy_spawn_interval = max(MIN_ENEMY_SPAWN_INTERVAL, 
                                                   self.enemy_spawn_interval * SPAWN_DECREASE_RATE)
                
                for star in self.energy_stars:
                    star.update()
                
                for enemy in self.enemies:
                    enemy.update(self.player.x, self.player.y)
                
                for particle in self.particles:
                    particle.update()
                self.particles = [p for p in self.particles if p.active]
                
                self.check_collisions()
        
        elif self.state_manager.state == GameState.GAME_OVER:
            for particle in self.particles:
                particle.update()
            self.particles = [p for p in self.particles if p.active]
    
    def draw_text_with_shadow(self, text: str, font: pygame.font.Font, 
                              pos: Tuple[int, int], color: Tuple[int, int, int]):
        shadow_surface = font.render(text, True, COLORS['text_shadow'])
        text_surface = font.render(text, True, color)
        
        shadow_rect = shadow_surface.get_rect(center=(pos[0] + 3, pos[1] + 3))
        text_rect = text_surface.get_rect(center=pos)
        
        self.screen.blit(shadow_surface, shadow_rect)
        self.screen.blit(text_surface, text_rect)
    
    def draw_lives_hearts(self):
        heart_size = 20
        start_x = 180
        y = 80
        
        for i in range(PLAYER_LIVES):
            x = start_x + i * (heart_size + 10)
            
            if i < self.player.lives:
                color = (255, 80, 80)
                glow_color = (255, 150, 150)
            else:
                color = (80, 80, 80)
                glow_color = (100, 100, 100)
            
            heart_surface = pygame.Surface((heart_size * 2, heart_size * 2), pygame.SRCALPHA)
            center = heart_size
            
            pygame.draw.circle(heart_surface, (*glow_color, 50), (center, center), heart_size)
            
            points = []
            for angle in range(0, 360, 5):
                rad = math.radians(angle)
                r = heart_size * 0.8 * (1 - 0.3 * abs(math.sin(rad * 2)))
                px = center + r * math.cos(rad - math.pi / 2)
                py = center + r * math.sin(rad - math.pi / 2) * 0.9
                points.append((px, py))
            
            if len(points) >= 3:
                pygame.draw.polygon(heart_surface, color, points)
            
            self.screen.blit(heart_surface, (x - heart_size, y - heart_size))
    
    def draw_title_screen(self):
        title_y = SCREEN_HEIGHT // 3
        pulse = 1 + 0.05 * math.sin(self.title_animation_phase)
        
        title_text = "Luminous Quest"
        subtitle_text = "发光收集冒险游戏"
        start_text = "按任意键开始"
        
        self.draw_text_with_shadow(title_text, self.english_font, 
                                  (SCREEN_WIDTH // 2, title_y), 
                                  (100, 200, 255))
        
        self.draw_text_with_shadow(subtitle_text, self.main_font,
                                  (SCREEN_WIDTH // 2, title_y + 60),
                                  (255, 215, 0))
        
        alpha = int(128 + 127 * math.sin(self.title_animation_phase * 2))
        start_surface = self.small_font.render(start_text, True, (255, 255, 255))
        start_surface.set_alpha(alpha)
        start_rect = start_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT * 2 // 3))
        self.screen.blit(start_surface, start_rect)
        
        controls_text = "WASD 或 方向键 移动 | 收集能量星 | 躲避暗影敌人"
        self.draw_text_with_shadow(controls_text, self.small_font,
                                  (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50),
                                  (200, 200, 200))
    
    def draw_game_screen(self):
        for star in self.energy_stars:
            star.draw(self.screen)
        
        for enemy in self.enemies:
            enemy.draw(self.screen)
        
        for particle in self.particles:
            particle.draw(self.screen)
        
        self.player.draw(self.screen)
        
        score_text = f"分数: {self.player.score}"
        self.draw_text_with_shadow(score_text, self.main_font, (100, 40), (255, 215, 0))
        
        lives_text = f"生命: {self.player.lives} / {PLAYER_LIVES}"
        self.draw_text_with_shadow(lives_text, self.small_font, (100, 80), (255, 100, 100))
        
        self.draw_lives_hearts()
    
    def draw_game_over_screen(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        
        game_over_text = "游戏结束"
        self.draw_text_with_shadow(game_over_text, self.title_font,
                                  (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3),
                                  (255, 50, 50))
        
        final_score_text = f"最终分数: {self.player.score}"
        self.draw_text_with_shadow(final_score_text, self.main_font,
                                  (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2),
                                  (255, 215, 0))
        
        restart_text = "按 空格键 返回标题"
        alpha = int(128 + 127 * math.sin(self.title_animation_phase * 2))
        restart_surface = self.small_font.render(restart_text, True, (255, 255, 255))
        restart_surface.set_alpha(alpha)
        restart_rect = restart_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT * 2 // 3))
        self.screen.blit(restart_surface, restart_rect)
    
    def draw_fade_overlay(self):
        if self.state_manager.fade_alpha > 0:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.fill((0, 0, 0))
            overlay.set_alpha(self.state_manager.fade_alpha)
            self.screen.blit(overlay, (0, 0))
    
    def draw(self):
        self.screen.blit(self.background_surface, (0, 0))
        
        for particle in self.background_particles:
            particle.draw(self.screen)
        
        if self.state_manager.state == GameState.TITLE:
            self.draw_title_screen()
        elif self.state_manager.state == GameState.PLAYING:
            self.draw_game_screen()
        elif self.state_manager.state == GameState.GAME_OVER:
            self.draw_game_screen()
            self.draw_game_over_screen()
        
        self.draw_fade_overlay()
        
        pygame.display.flip()
    
    def run(self):
        while self.running:
            dt = self.clock.tick(FPS)
            
            self.handle_events()
            self.update(dt)
            self.draw()
        
        pygame.quit()


def main():
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
