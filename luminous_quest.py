"""
Luminous Quest - 发光收集冒险游戏
一款精美的2D收集与躲避游戏，使用Pygame实现华丽的视觉效果
"""

import pygame
import random
import math
from enum import Enum, auto
from typing import List, Tuple, Optional

# =============================================================================
# 游戏配置常量
# =============================================================================

SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

# 字体配置 - 尝试加载系统字体以支持中文
FONT_CANDIDATES = [
    "simhei",           # 黑体 (Windows)
    "simsun",           # 宋体 (Windows)
    "microsoftyahei",   # 微软雅黑 (Windows)
    "simkai",           # 楷体 (Windows)
    "msgothic",         # 日文字体 (Windows)
    "wenquanyimicrohei", # 文泉驿 (Linux)
    "notosanscjksc",    # Noto Sans (Linux)
    "heiti tc",         # 黑体 (macOS)
    "arial unicode ms", # Arial Unicode
]

def get_chinese_font(size: int) -> pygame.font.Font:
    """尝试加载支持中文的系统字体"""
    for font_name in FONT_CANDIDATES:
        try:
            font = pygame.font.SysFont(font_name, size)
            # 测试是否能渲染中文
            test_surf = font.render("测试", True, (255, 255, 255))
            if test_surf.get_width() > 0:
                return font
        except:
            continue
    # 如果都失败，返回默认字体
    return pygame.font.Font(None, size)

# 颜色定义
COLOR_BG_DARK = (10, 15, 40)      # 深蓝
COLOR_BG_MID = (30, 20, 60)       # 紫色
COLOR_BG_LIGHT = (50, 30, 80)     # 浅紫

COLOR_PLAYER_CORE = (100, 200, 255)    # 亮蓝核心
COLOR_PLAYER_GLOW = (50, 150, 255)     # 蓝色光晕
COLOR_PLAYER_OUTER = (20, 80, 150)     # 外圈

COLOR_STAR_CORE = (255, 220, 100)      # 金色核心
COLOR_STAR_GLOW = (255, 180, 50)       # 金色光晕

COLOR_ENEMY_CORE = (80, 20, 40)        # 暗红核心
COLOR_ENEMY_GLOW = (40, 10, 30)        # 暗紫光晕
COLOR_ENEMY_SMOKE = (20, 5, 20)        # 烟雾

# 游戏参数
PLAYER_SPEED = 5
PLAYER_RADIUS = 15
PLAYER_MAX_HEALTH = 3
INVINCIBLE_TIME = 120  # 无敌帧数

ENEMY_SPEED = 1.5
ENEMY_RADIUS = 18
ENEMY_SPAWN_RATE = 120  # 敌人生成间隔（帧）

STAR_SPEED = 0.5
STAR_RADIUS = 10
STAR_SPAWN_RATE = 90    # 星星生成间隔（帧）
STAR_PULSE_SPEED = 0.05

PARTICLE_LIFE = 30
TRAIL_SPAWN_RATE = 3    # 拖尾粒子生成间隔

# =============================================================================
# 游戏状态枚举
# =============================================================================

class GameState(Enum):
    TITLE = auto()      # 标题画面
    PLAYING = auto()    # 游戏进行中
    GAME_OVER = auto()  # 游戏结束

# =============================================================================
# 粒子类
# =============================================================================

class Particle:
    """通用粒子类，支持多种粒子效果"""
    
    def __init__(self, x: float, y: float, vx: float, vy: float, 
                 color: Tuple[int, int, int], size: float, life: int,
                 shrink: bool = True, fade: bool = True):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.max_size = size
        self.life = life
        self.max_life = life
        self.shrink = shrink
        self.fade = fade
        self.dead = False
    
    def update(self):
        """更新粒子状态"""
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        
        if self.life <= 0:
            self.dead = True
            return
        
        # 缩小效果
        if self.shrink:
            life_ratio = self.life / self.max_life
            self.size = self.max_size * life_ratio
    
    def draw(self, surface: pygame.Surface):
        """绘制粒子"""
        if self.dead or self.size <= 0:
            return
        
        # 计算透明度
        alpha = int(255 * (self.life / self.max_life)) if self.fade else 255
        
        # 创建带透明度的表面
        particle_surf = pygame.Surface((int(self.size * 2), int(self.size * 2)), pygame.SRCALPHA)
        color_with_alpha = (*self.color, alpha)
        
        pygame.draw.circle(particle_surf, color_with_alpha, 
                          (int(self.size), int(self.size)), int(self.size))
        
        surface.blit(particle_surf, (int(self.x - self.size), int(self.y - self.size)))

# =============================================================================
# 星空背景粒子
# =============================================================================

class StarFieldParticle:
    """背景星空粒子，缓慢飘动"""
    
    def __init__(self):
        self.reset()
        self.y = random.randint(0, SCREEN_HEIGHT)  # 初始随机位置
    
    def reset(self):
        """重置粒子"""
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(-50, 0)
        self.size = random.uniform(1, 3)
        self.speed = random.uniform(0.2, 0.8)
        self.alpha = random.randint(50, 150)
        self.twinkle_speed = random.uniform(0.02, 0.05)
        self.twinkle_offset = random.uniform(0, math.pi * 2)
    
    def update(self):
        """更新位置"""
        self.y += self.speed
        if self.y > SCREEN_HEIGHT + 10:
            self.reset()
    
    def draw(self, surface: pygame.Surface, time: float):
        """绘制带闪烁效果的星星"""
        twinkle = math.sin(time * self.twinkle_speed + self.twinkle_offset)
        current_alpha = int(self.alpha * (0.7 + 0.3 * twinkle))
        
        star_surf = pygame.Surface((int(self.size * 4), int(self.size * 4)), pygame.SRCALPHA)
        color = (200, 220, 255, current_alpha)
        
        # 绘制十字星
        center = int(self.size * 2)
        pygame.draw.circle(star_surf, color, (center, center), int(self.size))
        # 十字光芒
        if self.size > 1.5:
            pygame.draw.line(star_surf, color, 
                           (center - int(self.size * 2), center),
                           (center + int(self.size * 2), center), 1)
            pygame.draw.line(star_surf, color,
                           (center, center - int(self.size * 2)),
                           (center, center + int(self.size * 2)), 1)
        
        surface.blit(star_surf, (int(self.x - self.size * 2), int(self.y - self.size * 2)))

# =============================================================================
# 玩家类
# =============================================================================

class Player:
    """玩家控制的球体，带光晕和拖尾效果"""
    
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.radius = PLAYER_RADIUS
        self.speed = PLAYER_SPEED
        self.health = PLAYER_MAX_HEALTH
        self.invincible_timer = 0
        self.flash_timer = 0
        
        # 拖尾粒子
        self.trail_particles: List[Particle] = []
        self.trail_counter = 0
        
        # 动画
        self.pulse_time = 0
    
    def update(self, keys):
        """更新玩家位置和状态"""
        # 移动
        dx, dy = 0, 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1
        
        # 归一化对角线移动
        if dx != 0 and dy != 0:
            dx *= 0.707
            dy *= 0.707
        
        self.x += dx * self.speed
        self.y += dy * self.speed
        
        # 边界限制
        self.x = max(self.radius, min(SCREEN_WIDTH - self.radius, self.x))
        self.y = max(self.radius, min(SCREEN_HEIGHT - self.radius, self.y))
        
        # 移动时产生拖尾
        if dx != 0 or dy != 0:
            self.trail_counter += 1
            if self.trail_counter >= TRAIL_SPAWN_RATE:
                self.trail_counter = 0
                self._spawn_trail_particle()
        
        # 更新无敌时间
        if self.invincible_timer > 0:
            self.invincible_timer -= 1
            self.flash_timer += 1
        
        # 更新拖尾粒子
        for particle in self.trail_particles[:]:
            particle.update()
            if particle.dead:
                self.trail_particles.remove(particle)
        
        self.pulse_time += 0.1
    
    def _spawn_trail_particle(self):
        """生成拖尾粒子"""
        offset = random.uniform(0, math.pi * 2)
        dist = random.uniform(0, self.radius * 0.5)
        px = self.x + math.cos(offset) * dist
        py = self.y + math.sin(offset) * dist
        
        particle = Particle(
            px, py,
            vx=random.uniform(-0.3, 0.3),
            vy=random.uniform(-0.3, 0.3),
            color=COLOR_PLAYER_GLOW,
            size=random.uniform(3, 6),
            life=random.randint(15, 25),
            shrink=True,
            fade=True
        )
        self.trail_particles.append(particle)
    
    def take_damage(self) -> bool:
        """受到伤害，返回是否成功受伤"""
        if self.invincible_timer > 0:
            return False
        
        self.health -= 1
        self.invincible_timer = INVINCIBLE_TIME
        self.flash_timer = 0
        return True
    
    def is_invincible(self) -> bool:
        """检查是否处于无敌状态"""
        return self.invincible_timer > 0
    
    def is_visible(self) -> bool:
        """检查是否可见（用于闪烁效果）"""
        if not self.is_invincible():
            return True
        return (self.flash_timer // 8) % 2 == 0
    
    def get_rect(self) -> pygame.Rect:
        """获取碰撞矩形"""
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface: pygame.Surface):
        """绘制玩家（带光晕效果）"""
        # 绘制拖尾
        for particle in self.trail_particles:
            particle.draw(surface)
        
        if not self.is_visible():
            return
        
        # 计算脉动大小
        pulse = 1 + 0.1 * math.sin(self.pulse_time)
        
        # 外层光晕（最大最淡）
        for i in range(5, 0, -1):
            alpha = int(30 * (6 - i) / 5)
            radius = self.radius * (1.5 + i * 0.4) * pulse
            glow_surf = pygame.Surface((int(radius * 2), int(radius * 2)), pygame.SRCALPHA)
            color = (*COLOR_PLAYER_OUTER, alpha)
            pygame.draw.circle(glow_surf, color, (int(radius), int(radius)), int(radius))
            surface.blit(glow_surf, (int(self.x - radius), int(self.y - radius)))
        
        # 中层光晕
        mid_radius = self.radius * 1.3 * pulse
        mid_surf = pygame.Surface((int(mid_radius * 2), int(mid_radius * 2)), pygame.SRCALPHA)
        pygame.draw.circle(mid_surf, (*COLOR_PLAYER_GLOW, 100), 
                          (int(mid_radius), int(mid_radius)), int(mid_radius))
        surface.blit(mid_surf, (int(self.x - mid_radius), int(self.y - mid_radius)))
        
        # 内层核心
        core_radius = self.radius * pulse
        core_surf = pygame.Surface((int(core_radius * 2), int(core_radius * 2)), pygame.SRCALPHA)
        pygame.draw.circle(core_surf, COLOR_PLAYER_CORE, 
                          (int(core_radius), int(core_radius)), int(core_radius))
        # 高光
        highlight_offset = core_radius * 0.3
        pygame.draw.circle(core_surf, (200, 240, 255), 
                          (int(core_radius - highlight_offset), 
                           int(core_radius - highlight_offset)), 
                          int(core_radius * 0.3))
        surface.blit(core_surf, (int(self.x - core_radius), int(self.y - core_radius)))

# =============================================================================
# 能量星类
# =============================================================================

class EnergyStar:
    """可收集的能量星，带脉动动画和光晕"""
    
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.radius = STAR_RADIUS
        self.pulse_phase = random.uniform(0, math.pi * 2)
        self.rotation = 0
        
        # 轻微漂移
        angle = random.uniform(0, math.pi * 2)
        self.vx = math.cos(angle) * STAR_SPEED
        self.vy = math.sin(angle) * STAR_SPEED
    
    def update(self):
        """更新位置和动画"""
        self.x += self.vx
        self.y += self.vy
        self.pulse_phase += STAR_PULSE_SPEED
        self.rotation += 2
    
    def is_off_screen(self) -> bool:
        """检查是否离开屏幕"""
        margin = 50
        return (self.x < -margin or self.x > SCREEN_WIDTH + margin or
                self.y < -margin or self.y > SCREEN_HEIGHT + margin)
    
    def get_rect(self) -> pygame.Rect:
        """获取碰撞矩形"""
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface: pygame.Surface):
        """绘制能量星"""
        # 脉动效果
        pulse = 1 + 0.2 * math.sin(self.pulse_phase)
        alpha_pulse = 0.8 + 0.2 * math.sin(self.pulse_phase + math.pi / 4)
        
        current_radius = self.radius * pulse
        
        # 外层光晕
        for i in range(4, 0, -1):
            glow_radius = current_radius * (1.2 + i * 0.3)
            alpha = int(40 * alpha_pulse * (5 - i) / 4)
            glow_surf = pygame.Surface((int(glow_radius * 2), int(glow_radius * 2)), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*COLOR_STAR_GLOW, alpha),
                             (int(glow_radius), int(glow_radius)), int(glow_radius))
            surface.blit(glow_surf, (int(self.x - glow_radius), int(self.y - glow_radius)))
        
        # 星形本体
        points = []
        num_points = 5
        for i in range(num_points * 2):
            angle = math.radians(self.rotation + i * 360 / (num_points * 2))
            if i % 2 == 0:
                r = current_radius
            else:
                r = current_radius * 0.4
            px = self.x + math.cos(angle) * r
            py = self.y + math.sin(angle) * r
            points.append((px, py))
        
        star_surf = pygame.Surface((int(current_radius * 3), int(current_radius * 3)), pygame.SRCALPHA)
        offset = current_radius * 1.5
        shifted_points = [(p[0] - self.x + offset, p[1] - self.y + offset) for p in points]
        pygame.draw.polygon(star_surf, COLOR_STAR_CORE, shifted_points)
        
        # 内部高光
        pygame.draw.circle(star_surf, (255, 240, 150),
                          (int(offset * 0.9), int(offset * 0.9)), int(current_radius * 0.3))
        
        surface.blit(star_surf, (int(self.x - offset), int(self.y - offset)))

# =============================================================================
# 敌人类
# =============================================================================

class Enemy:
    """暗影敌人，带烟雾效果"""
    
    def __init__(self, x: float, y: float, target: Player):
        self.x = x
        self.y = y
        self.target = target
        self.radius = ENEMY_RADIUS
        self.speed = ENEMY_SPEED * random.uniform(0.8, 1.2)
        
        # 烟雾粒子
        self.smoke_particles: List[Tuple[float, float, float, float]] = []
        self.smoke_timer = 0
        
        # 随机偏移（用于不规则移动）
        self.wander_angle = random.uniform(0, math.pi * 2)
        self.wander_speed = random.uniform(0.02, 0.05)
        self.flicker_timer = 0
    
    def update(self):
        """更新位置和动画"""
        # 计算朝向玩家的方向
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        
        if dist > 0:
            # 基础追踪方向
            target_angle = math.atan2(dy, dx)
            
            # 添加随机偏移使移动不那么精准
            self.wander_angle += random.uniform(-0.1, 0.1)
            wander_x = math.cos(self.wander_angle) * 0.3
            wander_y = math.sin(self.wander_angle) * 0.3
            
            # 混合方向
            move_x = (dx / dist) * 0.7 + wander_x
            move_y = (dy / dist) * 0.7 + wander_y
            
            # 归一化
            move_dist = math.sqrt(move_x * move_x + move_y * move_y)
            if move_dist > 0:
                self.x += (move_x / move_dist) * self.speed
                self.y += (move_y / move_dist) * self.speed
        
        # 生成烟雾
        self.smoke_timer += 1
        if self.smoke_timer >= 5:
            self.smoke_timer = 0
            offset = random.uniform(0, math.pi * 2)
            dist = random.uniform(0, self.radius)
            sx = self.x + math.cos(offset) * dist
            sy = self.y + math.sin(offset) * dist
            self.smoke_particles.append([sx, sy, random.uniform(5, 12), 1.0])
        
        # 更新烟雾
        for particle in self.smoke_particles[:]:
            particle[2] -= 0.15  # 缩小
            particle[3] -= 0.03  # 淡出
            if particle[2] <= 0 or particle[3] <= 0:
                self.smoke_particles.remove(particle)
        
        self.flicker_timer += 1
    
    def is_off_screen(self) -> bool:
        """检查是否离开屏幕"""
        margin = 100
        return (self.x < -margin or self.x > SCREEN_WIDTH + margin or
                self.y < -margin or self.y > SCREEN_HEIGHT + margin)
    
    def get_rect(self) -> pygame.Rect:
        """获取碰撞矩形"""
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface: pygame.Surface):
        """绘制敌人（带烟雾效果）"""
        # 绘制烟雾
        for px, py, size, alpha in self.smoke_particles:
            if size > 0 and alpha > 0:
                smoke_surf = pygame.Surface((int(size * 2), int(size * 2)), pygame.SRCALPHA)
                color = (*COLOR_ENEMY_SMOKE, int(100 * alpha))
                pygame.draw.circle(smoke_surf, color, (int(size), int(size)), int(size))
                surface.blit(smoke_surf, (int(px - size), int(py - size)))
        
        # 闪烁效果
        flicker = 0.9 + 0.1 * math.sin(self.flicker_timer * 0.2)
        
        # 外层暗光晕
        for i in range(3, 0, -1):
            glow_radius = self.radius * (1.2 + i * 0.25)
            alpha = int(30 * flicker * (4 - i) / 3)
            glow_surf = pygame.Surface((int(glow_radius * 2), int(glow_radius * 2)), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*COLOR_ENEMY_GLOW, alpha),
                             (int(glow_radius), int(glow_radius)), int(glow_radius))
            surface.blit(glow_surf, (int(self.x - glow_radius), int(self.y - glow_radius)))
        
        # 核心
        core_surf = pygame.Surface((int(self.radius * 2), int(self.radius * 2)), pygame.SRCALPHA)
        pygame.draw.circle(core_surf, COLOR_ENEMY_CORE,
                          (int(self.radius), int(self.radius)), int(self.radius))
        
        # 邪恶的眼睛
        eye_y = self.radius - 3
        eye_offset = self.radius * 0.4
        eye_glow = int(150 * flicker)
        pygame.draw.circle(core_surf, (eye_glow, 20, 20),
                          (int(self.radius - eye_offset), int(eye_y)), 3)
        pygame.draw.circle(core_surf, (eye_glow, 20, 20),
                          (int(self.radius + eye_offset), int(eye_y)), 3)
        
        surface.blit(core_surf, (int(self.x - self.radius), int(self.y - self.radius)))

# =============================================================================
# 游戏状态管理器
# =============================================================================

class GameStateManager:
    """管理游戏状态和场景切换"""
    
    def __init__(self):
        self.state = GameState.TITLE
        self.transition_alpha = 255
        self.transition_speed = 5
        self.in_transition = True
        
        # 游戏对象
        self.player: Optional[Player] = None
        self.stars: List[EnergyStar] = []
        self.enemies: List[Enemy] = []
        self.particles: List[Particle] = []
        self.starfield: List[StarFieldParticle] = []
        
        # 游戏数据
        self.score = 0
        self.spawn_star_timer = 0
        self.spawn_enemy_timer = 0
        self.game_time = 0
        
        # 初始化星空
        for _ in range(100):
            self.starfield.append(StarFieldParticle())
    
    def start_game(self):
        """开始新游戏"""
        self.player = Player(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
        self.stars.clear()
        self.enemies.clear()
        self.particles.clear()
        self.score = 0
        self.spawn_star_timer = 0
        self.spawn_enemy_timer = 0
        self.game_time = 0
        self.start_transition(GameState.PLAYING)
    
    def start_transition(self, new_state: GameState):
        """开始状态切换"""
        self.state = new_state
        self.transition_alpha = 255
        self.in_transition = True
    
    def update_transition(self):
        """更新过渡效果"""
        if self.in_transition:
            self.transition_alpha -= self.transition_speed
            if self.transition_alpha <= 0:
                self.transition_alpha = 0
                self.in_transition = False
    
    def spawn_star(self):
        """在屏幕边缘生成能量星"""
        side = random.randint(0, 3)
        margin = 30
        
        if side == 0:  # 上
            x = random.randint(margin, SCREEN_WIDTH - margin)
            y = -margin
        elif side == 1:  # 右
            x = SCREEN_WIDTH + margin
            y = random.randint(margin, SCREEN_HEIGHT - margin)
        elif side == 2:  # 下
            x = random.randint(margin, SCREEN_WIDTH - margin)
            y = SCREEN_HEIGHT + margin
        else:  # 左
            x = -margin
            y = random.randint(margin, SCREEN_HEIGHT - margin)
        
        self.stars.append(EnergyStar(x, y))
    
    def spawn_enemy(self):
        """在屏幕边缘生成敌人"""
        side = random.randint(0, 3)
        margin = 50
        
        if side == 0:
            x = random.randint(margin, SCREEN_WIDTH - margin)
            y = -margin
        elif side == 1:
            x = SCREEN_WIDTH + margin
            y = random.randint(margin, SCREEN_HEIGHT - margin)
        elif side == 2:
            x = random.randint(margin, SCREEN_WIDTH - margin)
            y = SCREEN_HEIGHT + margin
        else:
            x = -margin
            y = random.randint(margin, SCREEN_HEIGHT - margin)
        
        if self.player:
            self.enemies.append(Enemy(x, y, self.player))
    
    def create_explosion(self, x: float, y: float, color: Tuple[int, int, int], count: int = 10):
        """创建爆炸粒子效果"""
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 5)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            size = random.uniform(3, 8)
            life = random.randint(20, 40)
            self.particles.append(Particle(x, y, vx, vy, color, size, life))
    
    def update(self, keys):
        """更新游戏逻辑"""
        self.update_transition()
        
        # 更新星空背景
        for star in self.starfield:
            star.update()
        
        if self.state == GameState.PLAYING and not self.in_transition:
            self.game_time += 1
            
            if self.player:
                self.player.update(keys)
                
                # 生成星星
                self.spawn_star_timer += 1
                spawn_rate = max(30, STAR_SPAWN_RATE - self.game_time // 300)
                if self.spawn_star_timer >= spawn_rate:
                    self.spawn_star_timer = 0
                    self.spawn_star()
                
                # 生成敌人
                self.spawn_enemy_timer += 1
                enemy_spawn_rate = max(30, ENEMY_SPAWN_RATE - self.game_time // 200)
                if self.spawn_enemy_timer >= enemy_spawn_rate:
                    self.spawn_enemy_timer = 0
                    self.spawn_enemy()
                
                # 更新星星
                for star in self.stars[:]:
                    star.update()
                    if star.is_off_screen():
                        self.stars.remove(star)
                        continue
                    
                    # 碰撞检测
                    if self.player.get_rect().colliderect(star.get_rect()):
                        self.score += 10
                        self.create_explosion(star.x, star.y, COLOR_STAR_CORE, 15)
                        self.stars.remove(star)
                
                # 更新敌人
                for enemy in self.enemies[:]:
                    enemy.update()
                    if enemy.is_off_screen():
                        self.enemies.remove(enemy)
                        continue
                    
                    # 碰撞检测
                    if self.player.get_rect().colliderect(enemy.get_rect()):
                        if self.player.take_damage():
                            self.create_explosion(
                                (self.player.x + enemy.x) / 2,
                                (self.player.y + enemy.y) / 2,
                                COLOR_ENEMY_GLOW, 8
                            )
                            # 击退敌人
                            dx = enemy.x - self.player.x
                            dy = enemy.y - self.player.y
                            dist = math.sqrt(dx * dx + dy * dy)
                            if dist > 0:
                                enemy.x += (dx / dist) * 50
                                enemy.y += (dy / dist) * 50
                            
                            if self.player.health <= 0:
                                self.start_transition(GameState.GAME_OVER)
                
                # 更新粒子
                for particle in self.particles[:]:
                    particle.update()
                    if particle.dead:
                        self.particles.remove(particle)
    
    def draw_background(self, surface: pygame.Surface):
        """绘制动态径向渐变背景"""
        # 创建渐变背景
        for y in range(0, SCREEN_HEIGHT, 4):
            progress = y / SCREEN_HEIGHT
            
            # 深蓝到紫色的渐变
            r = int(COLOR_BG_DARK[0] + (COLOR_BG_MID[0] - COLOR_BG_DARK[0]) * progress)
            g = int(COLOR_BG_DARK[1] + (COLOR_BG_MID[1] - COLOR_BG_DARK[1]) * progress)
            b = int(COLOR_BG_DARK[2] + (COLOR_BG_MID[2] - COLOR_BG_DARK[2]) * progress)
            
            pygame.draw.line(surface, (r, g, b), (0, y), (SCREEN_WIDTH, y), 4)
        
        # 绘制中心光晕
        center_x, center_y = SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2
        for i in range(10, 0, -1):
            radius = 200 + i * 50
            alpha = int(15 * (11 - i) / 10)
            glow_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (40, 30, 70, alpha), (radius, radius), radius)
            surface.blit(glow_surf, (int(center_x - radius), int(center_y - radius)))
        
        # 绘制星空
        time = pygame.time.get_ticks() / 1000
        for star in self.starfield:
            star.draw(surface, time)
    
    def draw_ui(self, surface: pygame.Surface):
        """绘制UI界面"""
        font = get_chinese_font(36)
        
        if self.state == GameState.TITLE:
            # 标题
            title_font = get_chinese_font(72)
            title_text = "Luminous Quest"
            
            # 阴影
            shadow_surf = title_font.render(title_text, True, (0, 0, 0))
            shadow_rect = shadow_surf.get_rect(center=(SCREEN_WIDTH/2 + 3, SCREEN_HEIGHT/2 - 47))
            surface.blit(shadow_surf, shadow_rect)
            
            # 主文字
            title_surf = title_font.render(title_text, True, COLOR_PLAYER_CORE)
            title_rect = title_surf.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 - 50))
            surface.blit(title_surf, title_rect)
            
            # 副标题
            subtitle = "按任意键开始游戏"
            sub_surf = font.render(subtitle, True, (200, 200, 200))
            sub_rect = sub_surf.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 30))
            surface.blit(sub_surf, sub_rect)
            
            # 操作说明
            hint = "WASD 或方向键移动 | 收集星星 | 躲避暗影"
            hint_surf = get_chinese_font(24).render(hint, True, (150, 150, 150))
            hint_rect = hint_surf.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 70))
            surface.blit(hint_surf, hint_rect)
        
        elif self.state == GameState.PLAYING:
            # 分数（带阴影）
            score_text = f"分数: {self.score}"
            shadow_surf = font.render(score_text, True, (0, 0, 0))
            surface.blit(shadow_surf, (12, 12))
            score_surf = font.render(score_text, True, (255, 255, 255))
            surface.blit(score_surf, (10, 10))
            
            # 生命值
            for i in range(PLAYER_MAX_HEALTH):
                if i < (self.player.health if self.player else 0):
                    # 使用圆形代替心形符号
                    pygame.draw.circle(surface, (255, 80, 80), (20 + i * 30, 60), 10)
                    pygame.draw.circle(surface, (200, 50, 50), (20 + i * 30, 60), 10, 2)
                else:
                    pygame.draw.circle(surface, (60, 60, 60), (20 + i * 30, 60), 10, 2)
        
        elif self.state == GameState.GAME_OVER:
            # 游戏结束
            over_font = get_chinese_font(64)
            over_text = "游戏结束"
            
            shadow_surf = over_font.render(over_text, True, (0, 0, 0))
            shadow_rect = shadow_surf.get_rect(center=(SCREEN_WIDTH/2 + 3, SCREEN_HEIGHT/2 - 47))
            surface.blit(shadow_surf, shadow_rect)
            
            over_surf = over_font.render(over_text, True, (255, 80, 80))
            over_rect = over_surf.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 - 50))
            surface.blit(over_surf, over_rect)
            
            # 最终分数
            final_text = f"最终分数: {self.score}"
            final_surf = font.render(final_text, True, (255, 255, 255))
            final_rect = final_surf.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 10))
            surface.blit(final_surf, final_rect)
            
            # 重新开始提示
            restart = "按 R 重新开始 | 按 ESC 退出"
            restart_surf = get_chinese_font(28).render(restart, True, (180, 180, 180))
            restart_rect = restart_surf.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 50))
            surface.blit(restart_surf, restart_rect)
    
    def draw(self, surface: pygame.Surface):
        """主绘制函数"""
        # 绘制背景
        self.draw_background(surface)
        
        # 绘制游戏对象
        if self.state in (GameState.PLAYING, GameState.GAME_OVER):
            # 绘制星星
            for star in self.stars:
                star.draw(surface)
            
            # 绘制敌人
            for enemy in self.enemies:
                enemy.draw(surface)
            
            # 绘制粒子
            for particle in self.particles:
                particle.draw(surface)
            
            # 绘制玩家
            if self.player and self.state == GameState.PLAYING:
                self.player.draw(surface)
        
        # 绘制UI
        self.draw_ui(surface)
        
        # 绘制过渡效果
        if self.in_transition:
            trans_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            trans_surf.fill((0, 0, 0, self.transition_alpha))
            surface.blit(trans_surf, (0, 0))

# =============================================================================
# 主函数
# =============================================================================

def main():
    """游戏主入口"""
    pygame.init()
    pygame.display.set_caption("Luminous Quest - 发光收集冒险")
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()
    
    # 创建游戏状态管理器
    game = GameStateManager()
    running = True
    
    while running:
        # 事件处理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                
                elif game.state == GameState.TITLE:
                    game.start_game()
                
                elif game.state == GameState.GAME_OVER:
                    if event.key == pygame.K_r:
                        game.start_game()
        
        # 获取按键状态
        keys = pygame.key.get_pressed()
        
        # 更新游戏
        game.update(keys)
        
        # 绘制
        game.draw(screen)
        
        # 刷新屏幕
        pygame.display.flip()
        clock.tick(FPS)
    
    pygame.quit()

if __name__ == "__main__":
    main()
