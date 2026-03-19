import pygame
import random
import math
from enum import Enum

# 游戏常量
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# 颜色定义
COLOR_PLAYER = (100, 200, 255)
COLOR_PLAYER_GLOW = (150, 220, 255)
COLOR_ENERGY = (255, 215, 0)
COLOR_ENERGY_GLOW = (255, 240, 150)
COLOR_ENEMY = (40, 40, 50)
COLOR_ENEMY_GLOW = (60, 60, 80)
COLOR_TEXT = (255, 255, 255)
COLOR_TEXT_SHADOW = (0, 0, 0)

# 游戏状态枚举
class GameState(Enum):
    TITLE = 1
    PLAYING = 2
    GAME_OVER = 3

# 粒子类
class Particle:
    def __init__(self, x, y, color, size, lifespan, vx=0, vy=0):
        self.x = x
        self.y = y
        self.color = color
        self.size = size
        self.lifespan = lifespan
        self.max_lifespan = lifespan
        self.vx = vx
        self.vy = vy
        self.alpha = 255
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.lifespan -= 1
        self.alpha = int(255 * (self.lifespan / self.max_lifespan))
        self.size = max(1, self.size * 0.95)
    
    def draw(self, surface):
        temp_surface = pygame.Surface((int(self.size * 2), int(self.size * 2)), pygame.SRCALPHA)
        pygame.draw.circle(temp_surface, (*self.color, self.alpha), 
                         (int(self.size), int(self.size)), int(self.size))
        surface.blit(temp_surface, (int(self.x - self.size), int(self.y - self.size)))
    
    def is_dead(self):
        return self.lifespan <= 0

# 星空粒子
class StarParticle:
    def __init__(self):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.size = random.uniform(0.5, 2)
        self.speed = random.uniform(0.1, 0.3)
        self.alpha = random.randint(50, 200)
        self.pulse = random.uniform(0, math.pi * 2)
    
    def update(self):
        self.y += self.speed
        self.pulse += 0.05
        if self.y > SCREEN_HEIGHT:
            self.y = 0
            self.x = random.randint(0, SCREEN_WIDTH)
    
    def draw(self, surface):
        pulse_alpha = int(self.alpha * (0.5 + 0.5 * math.sin(self.pulse)))
        pygame.draw.circle(surface, (255, 255, 255, pulse_alpha), 
                         (int(self.x), int(self.y)), int(self.size))

# 玩家类
class Player:
    def __init__(self):
        self.x = SCREEN_WIDTH // 2
        self.y = SCREEN_HEIGHT // 2
        self.radius = 20
        self.speed = 5
        self.lives = 3
        self.invincible = False
        self.invincible_timer = 0
        self.blink_timer = 0
        self.trail_particles = []
    
    def update(self, keys):
        # 移动控制
        dx = 0
        dy = 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy = -self.speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy = self.speed
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx = -self.speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx = self.speed
        
        # 归一化对角移动
        if dx != 0 and dy != 0:
            dx *= 0.707
            dy *= 0.707
        
        self.x += dx
        self.y += dy
        
        # 边界限制
        self.x = max(self.radius, min(SCREEN_WIDTH - self.radius, self.x))
        self.y = max(self.radius, min(SCREEN_HEIGHT - self.radius, self.y))
        
        # 生成拖尾粒子
        if dx != 0 or dy != 0:
            self.trail_particles.append(Particle(
                self.x - dx * 2, self.y - dy * 2,
                COLOR_PLAYER_GLOW, random.uniform(5, 10),
                random.randint(15, 25)
            ))
        
        # 更新拖尾粒子
        for p in self.trail_particles[:]:
            p.update()
            if p.is_dead():
                self.trail_particles.remove(p)
        
        # 无敌状态更新
        if self.invincible:
            self.invincible_timer -= 1
            self.blink_timer += 1
            if self.invincible_timer <= 0:
                self.invincible = False
    
    def draw(self, surface):
        # 绘制拖尾粒子
        for p in self.trail_particles:
            p.draw(surface)
        
        # 闪烁效果
        if self.invincible and self.blink_timer % 10 < 5:
            return
        
        # 绘制多层光晕
        for i in range(5, 0, -1):
            glow_radius = self.radius + i * 8
            glow_alpha = 30 - i * 5
            temp_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(temp_surface, (*COLOR_PLAYER_GLOW, glow_alpha),
                             (glow_radius, glow_radius), glow_radius)
            surface.blit(temp_surface, (int(self.x - glow_radius), int(self.y - glow_radius)))
        
        # 绘制主体
        pygame.draw.circle(surface, COLOR_PLAYER, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), self.radius // 2)
    
    def take_damage(self):
        if not self.invincible:
            self.lives -= 1
            self.invincible = True
            self.invincible_timer = 120  # 2秒无敌
            self.blink_timer = 0
            return True
        return False
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)

# 能量星类
class EnergyStar:
    def __init__(self):
        # 从屏幕边缘生成
        side = random.randint(0, 3)
        if side == 0:  # 上
            self.x = random.randint(0, SCREEN_WIDTH)
            self.y = -30
        elif side == 1:  # 右
            self.x = SCREEN_WIDTH + 30
            self.y = random.randint(0, SCREEN_HEIGHT)
        elif side == 2:  # 下
            self.x = random.randint(0, SCREEN_WIDTH)
            self.y = SCREEN_HEIGHT + 30
        else:  # 左
            self.x = -30
            self.y = random.randint(0, SCREEN_HEIGHT)
        
        self.radius = 15
        self.pulse_phase = random.uniform(0, math.pi * 2)
        self.collected = False
        
        # 移动方向（向屏幕中心）
        center_x = SCREEN_WIDTH // 2 + random.randint(-100, 100)
        center_y = SCREEN_HEIGHT // 2 + random.randint(-100, 100)
        angle = math.atan2(center_y - self.y, center_x - self.x)
        self.speed_x = math.cos(angle) * 1.5
        self.speed_y = math.sin(angle) * 1.5
    
    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.pulse_phase += 0.1
    
    def draw(self, surface):
        pulse = 0.8 + 0.2 * math.sin(self.pulse_phase)
        current_radius = int(self.radius * pulse)
        
        # 金色光晕
        for i in range(4, 0, -1):
            glow_radius = current_radius + i * 6
            glow_alpha = 40 - i * 8
            temp_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(temp_surface, (*COLOR_ENERGY_GLOW, glow_alpha),
                             (glow_radius, glow_radius), glow_radius)
            surface.blit(temp_surface, (int(self.x - glow_radius), int(self.y - glow_radius)))
        
        # 星形主体
        points = []
        for i in range(10):
            angle = i * math.pi / 5 - math.pi / 2
            r = current_radius if i % 2 == 0 else current_radius * 0.5
            points.append((
                self.x + math.cos(angle) * r,
                self.y + math.sin(angle) * r
            ))
        pygame.draw.polygon(surface, COLOR_ENERGY, points)
        pygame.draw.circle(surface, (255, 255, 200), (int(self.x), int(self.y)), 4)
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def is_off_screen(self):
        return (self.x < -50 or self.x > SCREEN_WIDTH + 50 or
                self.y < -50 or self.y > SCREEN_HEIGHT + 50)

# 敌人类
class Enemy:
    def __init__(self):
        # 从屏幕边缘生成
        side = random.randint(0, 3)
        if side == 0:  # 上
            self.x = random.randint(0, SCREEN_WIDTH)
            self.y = -30
        elif side == 1:  # 右
            self.x = SCREEN_WIDTH + 30
            self.y = random.randint(0, SCREEN_HEIGHT)
        elif side == 2:  # 下
            self.x = random.randint(0, SCREEN_WIDTH)
            self.y = SCREEN_HEIGHT + 30
        else:  # 左
            self.x = -30
            self.y = random.randint(0, SCREEN_HEIGHT)
        
        self.radius = 18
        self.speed = 1.5
        self.smoke_particles = []
        self.blink_timer = 0
        self.random_offset = (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5))
    
    def update(self, player_x, player_y):
        # 向玩家移动，带有随机偏移
        angle = math.atan2(player_y - self.y, player_x - self.x)
        angle += self.random_offset[0] * math.sin(pygame.time.get_ticks() * 0.01)
        self.x += math.cos(angle) * self.speed
        self.y += math.sin(angle) * self.speed
        
        # 更新烟雾粒子
        if random.randint(0, 3) == 0:
            self.smoke_particles.append(Particle(
                self.x + random.randint(-10, 10),
                self.y + random.randint(-10, 10),
                COLOR_ENEMY_GLOW,
                random.uniform(3, 8),
                random.randint(20, 30),
                random.uniform(-0.3, 0.3),
                random.uniform(-0.3, 0.3)
            ))
        
        for p in self.smoke_particles[:]:
            p.update()
            if p.is_dead():
                self.smoke_particles.remove(p)
        
        self.blink_timer += 1
    
    def draw(self, surface):
        # 绘制烟雾粒子
        for p in self.smoke_particles:
            p.draw(surface)
        
        # 闪烁效果
        if self.blink_timer % 30 < 3:
            return
        
        # 暗影光晕
        for i in range(4, 0, -1):
            glow_radius = self.radius + i * 5
            glow_alpha = 30 - i * 6
            temp_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(temp_surface, (*COLOR_ENEMY_GLOW, glow_alpha),
                             (glow_radius, glow_radius), glow_radius)
            surface.blit(temp_surface, (int(self.x - glow_radius), int(self.y - glow_radius)))
        
        # 暗影主体
        pygame.draw.circle(surface, COLOR_ENEMY, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, (20, 20, 30), (int(self.x), int(self.y)), self.radius // 2)
        # 邪恶眼睛
        eye_offset = 6
        pygame.draw.circle(surface, (150, 50, 50), 
                         (int(self.x - eye_offset), int(self.y - 3)), 3)
        pygame.draw.circle(surface, (150, 50, 50), 
                         (int(self.x + eye_offset), int(self.y - 3)), 3)
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def is_off_screen(self):
        return (self.x < -100 or self.x > SCREEN_WIDTH + 100 or
                self.y < -100 or self.y > SCREEN_HEIGHT + 100)

# 游戏状态管理器
class GameStateManager:
    def __init__(self):
        self.state = GameState.TITLE
        self.fade_alpha = 255
        self.fade_direction = 1  # 初始开始淡入
        self.next_state = None
    
    def start_fade(self, direction, next_state=None):
        self.fade_direction = direction
        self.next_state = next_state
        if direction == 1:
            self.fade_alpha = 255  # 从全黑开始淡入
        else:
            self.fade_alpha = 0  # 从透明开始淡出
    
    def update(self):
        if self.fade_direction != 0:
            # 淡入：alpha从255降到0 (direction = 1) - 显示内容
            # 淡出：alpha从0升到255 (direction = -1) - 黑屏
            self.fade_alpha -= self.fade_direction * 5
            
            if self.fade_alpha <= 0:
                # 淡入完成 - 完全显示内容
                self.fade_alpha = 0
                self.fade_direction = 0
                # 清除next_state，避免重复切换
                self.next_state = None
            elif self.fade_alpha >= 255:
                # 淡出完成 - 完全黑屏
                self.fade_alpha = 255
                self.fade_direction = 0
                # 此时才真正切换状态并开始淡入
                if self.next_state and self.next_state != self.state:
                    self.state = self.next_state
                    # 立即开始淡入显示新状态
                    self.fade_direction = 1
    
    def draw_fade(self, surface):
        if self.fade_alpha > 0:
            fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            fade_surface.fill((0, 0, 0))
            fade_surface.set_alpha(self.fade_alpha)
            surface.blit(fade_surface, (0, 0))

# 绘制渐变背景
def draw_gradient_background(surface):
    # 径向渐变
    center_x = SCREEN_WIDTH // 2
    center_y = SCREEN_HEIGHT // 2
    max_radius = math.sqrt(center_x ** 2 + center_y ** 2)
    
    for i in range(20):
        ratio = i / 20
        radius = int(max_radius * ratio)
        # 深蓝到紫色渐变
        r = int(20 + ratio * 60)
        g = int(20 + ratio * 40)
        b = int(60 + ratio * 80)
        temp_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(temp_surface, (r, g, b, 30),
                         (radius, radius), radius)
        surface.blit(temp_surface, (center_x - radius, center_y - radius))

# 主游戏类
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Luminous Quest")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
        
        self.state_manager = GameStateManager()
        self.player = None
        self.energy_stars = []
        self.enemies = []
        self.particles = []
        self.stars = [StarParticle() for _ in range(100)]
        self.score = 0
        self.spawn_timer = 0
        self.difficulty = 1
        
        self.running = True
    
    def reset_game(self):
        self.player = Player()
        self.energy_stars = []
        self.enemies = []
        self.particles = []
        self.score = 0
        self.spawn_timer = 0
        self.difficulty = 1
    
    def spawn_energy_star(self):
        if random.randint(0, 100) < 3:
            self.energy_stars.append(EnergyStar())
    
    def spawn_enemy(self):
        spawn_rate = max(50, 150 - int(self.difficulty * 10))
        if random.randint(0, spawn_rate) < 2:
            self.enemies.append(Enemy())
    
    def create_explosion(self, x, y, color, count=20):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 5)
            self.particles.append(Particle(
                x, y, color,
                random.uniform(3, 8),
                random.randint(20, 40),
                math.cos(angle) * speed,
                math.sin(angle) * speed
            ))
    
    def check_collisions(self):
        # 玩家与能量星碰撞
        for star in self.energy_stars[:]:
            if self.player.get_rect().colliderect(star.get_rect()):
                self.score += 10
                self.create_explosion(star.x, star.y, COLOR_ENERGY)
                self.energy_stars.remove(star)
        
        # 玩家与敌人碰撞
        for enemy in self.enemies[:]:
            if self.player.get_rect().colliderect(enemy.get_rect()):
                if self.player.take_damage():
                    # 击退敌人
                    angle = math.atan2(enemy.y - self.player.y, enemy.x - self.player.x)
                    enemy.x += math.cos(angle) * 50
                    enemy.y += math.sin(angle) * 50
                    self.create_explosion(self.player.x, self.player.y, (255, 100, 100), 10)
                    if self.player.lives <= 0:
                        self.state_manager.start_fade(-1, GameState.GAME_OVER)
    
    def draw_text_with_shadow(self, surface, text, font, x, y, color=COLOR_TEXT):
        # 阴影
        shadow = font.render(text, True, COLOR_TEXT_SHADOW)
        surface.blit(shadow, (x + 2, y + 2))
        # 正文
        text_surface = font.render(text, True, color)
        surface.blit(text_surface, (x, y))
    
    def draw_ui(self, surface):
        # 分数
        self.draw_text_with_shadow(surface, f"Score: {self.score}", self.font_medium, 20, 20)
        
        # 生命值
        lives_text = self.font_medium.render(f"Lives: {self.player.lives}", True, COLOR_TEXT)
        surface.blit(lives_text, (SCREEN_WIDTH - 150, 20))
        
        # 绘制生命图标
        for i in range(self.player.lives):
            life_x = SCREEN_WIDTH - 170 - i * 30
            life_y = 60
            pygame.draw.circle(surface, COLOR_PLAYER, (life_x, life_y), 10)
            pygame.draw.circle(surface, (255, 255, 255), (life_x, life_y), 5)
    
    def draw_title(self, surface):
        # 标题
        title_text = self.font_large.render("Luminous Quest", True, (200, 230, 255))
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
        
        # 标题光晕效果
        glow_surface = pygame.Surface((title_rect.width + 40, title_rect.height + 40), pygame.SRCALPHA)
        glow_surface.fill((0, 0, 0, 0))
        for i in range(5):
            temp_text = self.font_large.render("Luminous Quest", True, (100, 150, 255, 50 - i * 10))
            temp_rect = temp_text.get_rect(center=(glow_surface.get_width() // 2, glow_surface.get_height() // 2))
            glow_surface.blit(temp_text, temp_rect.move(i * 2, i * 2))
            glow_surface.blit(temp_text, temp_rect.move(-i * 2, -i * 2))
        
        surface.blit(glow_surface, (title_rect.x - 20, title_rect.y - 20))
        surface.blit(title_text, title_rect)
        
        # 提示文字
        prompt_text = self.font_small.render("Press any key to start", True, (200, 200, 200))
        prompt_rect = prompt_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50))
        surface.blit(prompt_text, prompt_rect)
        
        # 闪烁效果
        if pygame.time.get_ticks() % 1000 < 500:
            pygame.draw.circle(surface, COLOR_ENERGY, 
                             (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 100), 8)
    
    def draw_game_over(self, surface):
        # 半透明背景
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, 0))
        
        # 游戏结束文字
        game_over_text = self.font_large.render("Game Over", True, (255, 100, 100))
        game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 80))
        surface.blit(game_over_text, game_over_rect)
        
        # 最终分数
        score_text = self.font_medium.render(f"Final Score: {self.score}", True, COLOR_TEXT)
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        surface.blit(score_text, score_rect)
        
        # 提示文字
        prompt_text = self.font_small.render("Press any key to restart", True, (200, 200, 200))
        prompt_rect = prompt_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 80))
        surface.blit(prompt_text, prompt_rect)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.KEYDOWN:
                if self.state_manager.state == GameState.TITLE:
                    self.reset_game()
                    self.state_manager.start_fade(-1, GameState.PLAYING)
                elif self.state_manager.state == GameState.GAME_OVER:
                    self.state_manager.start_fade(-1, GameState.TITLE)
    
    def update(self):
        keys = pygame.key.get_pressed()
        
        # 更新星空粒子
        for star in self.stars:
            star.update()
        
        # 更新状态管理器
        self.state_manager.update()
        
        if self.state_manager.state == GameState.PLAYING:
            # 只有当玩家还活着且不是在淡出过渡期间才允许移动
            if self.player.lives > 0 and self.state_manager.fade_direction != -1:
                # 更新玩家（淡入期间更新位置确保可见）
                self.player.update(keys)
            
            # 生成新对象（淡入完成后才生成）
            if self.state_manager.fade_direction == 0:
                self.spawn_timer += 1
                self.spawn_energy_star()
                self.spawn_enemy()
                
                # 增加难度
                if self.spawn_timer % 600 == 0:
                    self.difficulty += 0.1
            
            # 更新能量星
            for star in self.energy_stars[:]:
                star.update()
                if star.is_off_screen():
                    self.energy_stars.remove(star)
            
            # 更新敌人
            for enemy in self.enemies[:]:
                enemy.update(self.player.x, self.player.y)
                if enemy.is_off_screen():
                    self.enemies.remove(enemy)
            
            # 更新粒子
            for p in self.particles[:]:
                p.update()
                if p.is_dead():
                    self.particles.remove(p)
            
            # 碰撞检测（淡入完成后才检测）
            if self.state_manager.fade_direction == 0:
                self.check_collisions()
    
    def draw(self):
        # 清除屏幕
        self.screen.fill((10, 10, 30))
        
        # 绘制渐变背景
        draw_gradient_background(self.screen)
        
        # 绘制星空
        for star in self.stars:
            star.draw(self.screen)
        
        if self.state_manager.state == GameState.TITLE:
            self.draw_title(self.screen)
        
        elif self.state_manager.state == GameState.PLAYING:
            # 绘制能量星
            for star in self.energy_stars:
                star.draw(self.screen)
            
            # 绘制敌人
            for enemy in self.enemies:
                enemy.draw(self.screen)
            
            # 绘制玩家
            self.player.draw(self.screen)
            
            # 绘制爆炸粒子
            for p in self.particles:
                p.draw(self.screen)
            
            # 绘制UI
            self.draw_ui(self.screen)
        
        elif self.state_manager.state == GameState.GAME_OVER:
            # 绘制游戏结束前的场景
            for star in self.energy_stars:
                star.draw(self.screen)
            for enemy in self.enemies:
                enemy.draw(self.screen)
            for p in self.particles:
                p.draw(self.screen)
            
            self.draw_game_over(self.screen)
        
        # 绘制淡入淡出效果
        self.state_manager.draw_fade(self.screen)
        
        pygame.display.flip()
    
    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
