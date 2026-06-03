# ===========================================================
# 模块导入
# ===========================================================
import pygame  # 游戏开发库
import random  # 随机数生成
import sys     # 系统操作
import math    # 数学运算
import os      # 文件路径操作

# ===========================================================
# 全局常量
# ===========================================================
SCREEN_WIDTH = 900   # 屏幕宽度（像素）
SCREEN_HEIGHT = 600  # 屏幕高度（像素）
FPS = 60            # 帧率（每秒刷新次数）

# 颜色常量（RGB格式）
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 120, 255)
PURPLE = (150, 50, 255)
ORANGE = (255, 150, 0)
GRAY = (100, 100, 100)
YELLOW = (255, 255, 0)
BROWN = (120, 60, 30)
CYAN = (0, 255, 255)
DARK_GREEN = (0, 150, 0)
LIGHT_GRAY = (180, 180, 180)
PINK = (255, 100, 150)

ROAD_WIDTH = 120  # 道路宽度

GAME_STATE = "menu"  # 游戏状态：menu(菜单)/select(选关)/game(游戏中)/build(建造)/sell(出售)/deploy(部署)

# 关卡1的道路中心点（从左到右的路径点）
ROAD1_CENTER = [
    (50, 280), (250, 280), (450, 280), (650, 280), (850, 280)
]
# 道路偏移量（让敌人走不同车道）
OFFSET_TOP = -35   # 上车道偏移
OFFSET_MID = 0     # 中车道偏移
OFFSET_BOT = 35    # 下车道偏移

# 关卡2的岔路点（两条路汇合到中间）
ROAD2_UP_CENTER = [    # 上方来路
    (50, 150), (250, 150), (400, 280), (600, 280), (850, 280)
]
ROAD2_DOWN_CENTER = [  # 下方来路
    (50, 410), (250, 410), (400, 280), (600, 280), (850, 280)
]

TOWER_SPOT_RADIUS = 22  # 塔位半径
BUILD_SPOT = None       # 当前选中的建造位置
SELL_TOWER = None       # 当前选中的要出售的塔
DEPLOY_BARRACKS = None  # 当前选中的要部署的兵营


# ===========================================================
# 波次数据配置（只有1级小怪）
# ===========================================================
class WaveData:
    """波次数据类 - 定义每一波的敌人配置"""
    
    def __init__(self, wave_num, total_waves=15):
        self.wave_num = wave_num              # 当前波次编号
        self.total_waves = total_waves       # 总波次数
        self.enemy_configs = []               # 敌人配置列表
        self.preparation_time = 30            # 准备时间（帧）
        self.spawn_interval = 30              # 出怪间隔（帧）
        self._generate_wave_data()            # 生成波次数据
    
    def _generate_wave_data(self):
        """根据波次生成敌人数量和配置"""
        wave = self.wave_num
        
        # 根据波次设置1级小怪的数量
        if wave <= 3:
            # 初期：少量敌人，较慢出怪
            self._add_config(1, 5 + wave * 2, 40)
        elif wave <= 6:
            # 中期：中等数量敌人
            self._add_config(1, 12 + (wave - 3) * 3, 35)
        elif wave <= 9:
            # 中后期：较多敌人
            self._add_config(1, 22 + (wave - 6) * 4, 30)
        elif wave <= 12:
            # 后期：大量敌人
            self._add_config(1, 35 + (wave - 9) * 5, 25)
        else:
            # 最终波次：海量敌人
            self._add_config(1, 60 + (wave - 12) * 8, 20)
        
        # 动态调整出怪间隔和准备时间（波次越高越快）
        self.spawn_interval = max(15, 45 - wave)
        self.preparation_time = max(30, 60 - wave)
    
    def _add_config(self, enemy_level, count, interval):
        """添加一种敌人的配置"""
        # 只添加1级敌人
        if enemy_level == 1:
            self.enemy_configs.append({
                'level': enemy_level,   # 敌人等级
                'count': count,         # 数量
                'interval': interval    # 出怪间隔
            })


# ===========================================================
# 出怪口按钮类
# ===========================================================
class SpawnButton:
    """出怪口按钮 - 点击后开始出怪"""
    
    def __init__(self, x, y):
        self.x = x                      # X坐标
        self.y = y                      # Y坐标
        self.radius = 25                # 半径
        self.base_color = (200, 50, 50) # 基础颜色（暗红）
        self.hover_color = (255, 80, 80) # 悬停颜色（亮红）
        self.active_color = (255, 200, 50) # 激活颜色（金色）
        self.current_color = self.base_color  # 当前颜色
        self.pulse_timer = 0            # 脉冲动画计时器
        self.pulse_speed = 3            # 脉冲速度
        self.wave_number = 0            # 波次编号
        self.is_ready = True            # 是否就绪（可以出怪）
        self.is_hover = False           # 鼠标是否悬停
        self.visible = True             # 可见性
    
    def update(self, wave_num, is_ready):
        """更新按钮状态"""
        self.wave_number = wave_num
        self.is_ready = is_ready
        self.pulse_timer += 1
        
        # 波次就绪时显示按钮
        self.visible = is_ready
        
        # 根据状态设置颜色
        if is_ready:
            self.current_color = self.active_color
        elif self.is_hover:
            self.current_color = self.hover_color
        else:
            self.current_color = self.base_color
    
    def check_hover(self, mx, my):
        """检查鼠标是否悬停"""
        if not self.visible:
            self.is_hover = False
            return False
        # 计算鼠标到按钮中心的距离
        self.is_hover = ((mx - self.x)**2 + (my - self.y)**2)**0.5 < self.radius
        return self.is_hover
    
    def is_clicked(self, mx, my):
        """检查是否被点击"""
        if not self.visible:
            return False
        return ((mx - self.x)**2 + (my - self.y)**2)**0.5 < self.radius
    
    def draw(self, window):
        """绘制按钮"""
        if not self.visible:
            return
            
        # 脉冲效果（波次就绪时产生光晕）
        if self.is_ready:
            pulse = abs(math.sin(self.pulse_timer * self.pulse_speed * math.pi / 180))
            pulse_radius = self.radius + pulse * 12
            
            # 外圈光晕
            for i in range(3):
                glow_radius = pulse_radius + i * 8
                alpha = int((30 - i * 10) * (0.5 + pulse * 0.5))
                if alpha > 0:
                    glow_surf = pygame.Surface((glow_radius * 2 + 4, glow_radius * 2 + 4), pygame.SRCALPHA)
                    pygame.draw.circle(glow_surf, (255, 200, 50, alpha),
                                      (glow_radius + 2, glow_radius + 2), glow_radius)
                    window.blit(glow_surf, (self.x - glow_radius - 2, self.y - glow_radius - 2))
        
        # 主按钮大小（悬停时放大）
        base_radius = self.radius
        if self.is_hover:
            base_radius = self.radius + 3
        
        # 绘制阴影
        shadow_surf = pygame.Surface((base_radius * 2 + 6, base_radius * 2 + 6), pygame.SRCALPHA)
        pygame.draw.circle(shadow_surf, (0, 0, 0, 100),
                          (base_radius + 3, base_radius + 5), base_radius)
        window.blit(shadow_surf, (self.x - base_radius - 3, self.y - base_radius - 5))
        
        # 绘制按钮主体
        pygame.draw.circle(window, self.current_color, (self.x, self.y), base_radius)
        pygame.draw.circle(window, WHITE, (self.x, self.y), base_radius, 2)
        
        # 内圈装饰
        inner_radius = base_radius - 5
        pygame.draw.circle(window, (150, 30, 30), (self.x, self.y), inner_radius)
        pygame.draw.circle(window, WHITE, (self.x, self.y), inner_radius, 1)
        
        # 骷髅图标（表示出怪口）
        skull_color = WHITE
        eye_size = 6
        pygame.draw.circle(window, skull_color, (self.x - 7, self.y - 4), eye_size)
        pygame.draw.circle(window, skull_color, (self.x + 7, self.y - 4), eye_size)
        pygame.draw.circle(window, self.current_color, (self.x - 7, self.y - 4), 3)
        pygame.draw.circle(window, self.current_color, (self.x + 7, self.y - 4), 3)
        
        # 骷髅嘴巴
        mouth_y = self.y + 3
        pygame.draw.line(window, skull_color, (self.x - 8, mouth_y), (self.x - 3, mouth_y + 4), 2)
        pygame.draw.line(window, skull_color, (self.x + 8, mouth_y), (self.x + 3, mouth_y + 4), 2)
        pygame.draw.line(window, skull_color, (self.x - 3, mouth_y + 4), (self.x + 3, mouth_y + 4), 2)
        
        # 显示波次数字
        font = pygame.font.Font(None, 20)
        wave_text = font.render(str(self.wave_number), True, WHITE)
        text_rect = wave_text.get_rect(center=(self.x, self.y + 1))
        window.blit(wave_text, text_rect)
        
        # 鼠标悬停提示
        if self.is_hover:
            font = pygame.font.Font(None, 18)
            if self.is_ready:
                hint_text = font.render("Click to send Wave!", True, YELLOW)
            else:
                hint_text = font.render("Wave in progress...", True, LIGHT_GRAY)
            text_rect = hint_text.get_rect(center=(self.x, self.y - 40))
            
            # 提示背景
            bg_rect = text_rect.inflate(20, 10)
            bg_surf = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
            bg_surf.fill((0, 0, 0, 180))
            window.blit(bg_surf, bg_rect)
            window.blit(hint_text, text_rect)


# ===========================================================
# ImageManager - 图片加载管理
# ===========================================================
class ImageManager:
    """图片资源管理器 - 负责加载和缓存所有游戏图片"""
    
    def __init__(self):
        self.images = {}  # 图片字典缓存

    def load_all_images(self):
        """加载所有游戏图片资源"""
        # 箭塔相关图片
        self.images['arrow_base'] = self.load_image('tower_spot_empty', (80, 70))
        self.images['archer_idle'] = self.load_image('archer_idle', (40, 55))
        self.images['archer_draw'] = self.load_image('archer_draw', (40, 58))
        self.images['archer_shoot'] = self.load_image('archer_shoot', (40, 55))
        self.images['archer_recover'] = self.load_image('archer_recover', (42, 55))

        # 法师塔相关图片
        self.images['mage_base'] = self.load_image('mage_tower_base', (80, 65))
        self.images['mage_idle'] = self.load_image('mage_idle', (55, 60))
        self.images['mage_cast'] = self.load_mage_cast_frames('mage_cast', 2, (55, 60))
        self.images['mage_projectile'] = self.load_image('mage_projectile', (36, 36))
        self.images['mage_hit_1'] = self.load_image('mage_hit_1', (55, 55))
        self.images['mage_hit_2'] = self.load_image('mage_hit_2', (60, 55))

        # 兵营相关图片
        self.images['barracks_base'] = self.load_image('barracks_base', (100, 90))
        self.images['soldier_idle'] = self.load_image('soldier_idle', (40, 50))
        self.images['soldier_walk'] = self.load_soldier_frames('soldier_walk', 2, (40, 50), True)
        self.images['soldier_attack'] = self.load_soldier_frames('soldier_attack', 2, (45, 50), False)
        self.images['soldier_death_0'] = self.load_image('soldier_death_0', (40, 50))
        self.images['soldier_death_1'] = self.load_image('soldier_death_1', (42, 50))
        self.images['soldier_death_2'] = self.load_image('soldier_death_2', (50, 50))
        self.images['soldier_death_3'] = self.load_image('soldier_death_3', (65, 50))
        self.images['soldier_death_4'] = self.load_image('soldier_death_4', (65, 30))

        # 炮塔相关图片
        self.images['cannon_base'] = self.load_image('cannon_tower_base', (100, 100))
        self.images['cannon_idle'] = self.load_image('cannon_idle', (60, 55))
        self.images['cannon_shoot_0'] = self.load_image('cannon_shoot_0', (62, 55))
        self.images['cannon_shoot_1'] = self.load_image('cannon_shoot_1', (60, 55))
        self.images['cannon_hit_0'] = self.load_image('cannon_hit_0', (55, 50))
        self.images['cannon_hit_1'] = self.load_image('cannon_hit_1', (55, 50))
        self.images['cannon_hit_2'] = self.load_image('cannon_hit_2', (65, 50))

        # UI图标
        self.images['arrow'] = self.load_image('arrow', (36, 36))
        self.images['mage'] = self.load_image('mage', (36, 36))
        self.images['cannon'] = self.load_image('cannon', (36, 36))
        self.images['barracks'] = self.load_image('barracks', (40, 40))
        self.images['tower_spot'] = self.load_image('tower_spot', (80, 80))
        self.images['soldier'] = self.load_image('soldier', (20, 20))

        # 建造图标
        self.images['build_arrow'] = self.load_image('build_arrow', (64, 64))
        self.images['build_mage'] = self.load_image('build_mage', (64, 64))
        self.images['build_cannon'] = self.load_image('build_cannon', (64, 64))
        self.images['build_barracks'] = self.load_image('build_barracks', (64, 64))

        # 背景图片
        # 加载主菜单背景图片，缩放到屏幕尺寸
        self.images['menu_bg'] = self.load_image('menu_background', (SCREEN_WIDTH, SCREEN_HEIGHT))
        # 加载选关界面背景图片，缩放到屏幕尺寸
        self.images['select_bg'] = self.load_image('select_background', (SCREEN_WIDTH, SCREEN_HEIGHT))

        # 特效图片
        self.images['arrow_frames'] = self.load_arrow_frames('arrow_projectile', 3)
        self.images['explosion_1'] = self.load_image('explosion_1', (60, 45))
        self.images['explosion_2'] = self.load_image('explosion_2', (55, 45))
        self.images['explosion_3'] = self.load_image('explosion_3', (60, 45))

    def load_image(self, name, size):
        """加载单张图片并缩放到指定尺寸"""
        path = f"images/{name}.png"
        if os.path.exists(path):
            try:
                img = pygame.image.load(path).convert_alpha()
                return pygame.transform.scale(img, size)
            except:
                pass
        return None  # 图片不存在时返回None

    def load_arrow_frames(self, name, frame_count):
        """加载箭矢动画帧（水平排列的精灵表）"""
        path = f"images/{name}.png"
        if os.path.exists(path):
            try:
                sheet = pygame.image.load(path).convert_alpha()
                sheet_w = sheet.get_width()
                sheet_h = sheet.get_height()
                frame_w = sheet_w // frame_count
                frames = []
                for i in range(frame_count):
                    rect = pygame.Rect(i * frame_w, 0, frame_w, sheet_h)
                    frame = sheet.subsurface(rect).copy()
                    frame = pygame.transform.scale(frame, (48, 16))
                    frames.append(frame)
                return frames
            except:
                pass
        return None

    def load_mage_cast_frames(self, name, frame_count, frame_size):
        """加载法师施法动画帧"""
        path = f"images/{name}.png"
        if os.path.exists(path):
            try:
                sheet = pygame.image.load(path).convert_alpha()
                sheet_w = sheet.get_width()
                sheet_h = sheet.get_height()
                frame_w = sheet_w // frame_count
                frames = []
                for i in range(frame_count):
                    rect = pygame.Rect(i * frame_w, 0, frame_w, sheet_h)
                    frame = sheet.subsurface(rect).copy()
                    frame = pygame.transform.scale(frame, frame_size)
                    frames.append(frame)
                return frames
            except:
                pass
        return None

    def load_soldier_frames(self, name, frame_count, frame_size, vertical):
        """加载士兵动画帧（支持垂直或水平排列）"""
        path = f"images/{name}.png"
        if os.path.exists(path):
            try:
                sheet = pygame.image.load(path).convert_alpha()
                sheet_w = sheet.get_width()
                sheet_h = sheet.get_height()
                if vertical:
                    # 垂直排列的动画帧
                    frame_h = sheet_h // frame_count
                    frames = []
                    for i in range(frame_count):
                        rect = pygame.Rect(0, i * frame_h, sheet_w, frame_h)
                        frame = sheet.subsurface(rect).copy()
                        frame = pygame.transform.scale(frame, frame_size)
                        frames.append(frame)
                    return frames
                else:
                    # 水平排列的动画帧
                    frame_w = sheet_w // frame_count
                    frames = []
                    for i in range(frame_count):
                        rect = pygame.Rect(i * frame_w, 0, frame_w, sheet_h)
                        frame = sheet.subsurface(rect).copy()
                        frame = pygame.transform.scale(frame, frame_size)
                        frames.append(frame)
                    return frames
            except:
                pass
        return None

    def get_image(self, name, size=None):
        """获取图片资源（可选的尺寸缩放）"""
        img = self.images.get(name)
        if img and size:
            if isinstance(img, list):
                return [pygame.transform.scale(f, size) for f in img]
            return pygame.transform.scale(img, size)
        return img


# 创建全局图片管理器实例
image_manager = ImageManager()


# ===========================================================
# Enemy - 敌人类（只有1级）
# ===========================================================
class Enemy:
    """敌人类 - 沿着指定路径移动，被塔攻击"""
    
    def __init__(self, level, path_offset=None):
        # 强制所有敌人都使用1级（简化游戏难度）
        actual_level = 1
        self.path = []  # 路径点列表
        
        # 设置路径
        if path_offset:
            self.path = path_offset
        else:
            # 随机选择一条车道（上/中/下）
            off = random.choice([OFFSET_TOP, OFFSET_MID, OFFSET_BOT])
            base = ROAD1_CENTER
            for (x, y) in base:
                self.path.append((x, y + off))
        
        # 初始化位置
        self.x, self.y = self.path[0]
        self.path_index = 0  # 当前路径点索引
        
        # 属性设置
        original_speed = 1.8 + actual_level * 0.2
        self.speed = original_speed * 0.6  # 移动速度
        self.hp = 25 + actual_level * 15   # 生命值
        self.max_hp = self.hp              # 最大生命值
        self.radius = 25                  # 碰撞半径
        self.level = actual_level          # 等级
        self.color = RED                   # 颜色（备用）
        self.live = True                  # 是否存活
        
        # 战斗相关
        self.blocked = False              # 是否被士兵阻挡
        self.blocking_soldiers = []       # 阻挡的士兵列表
        self.damage = 5 + actual_level * 2    # 攻击力
        self.attack_speed = 40            # 攻击速度
        self.attack_timer = 0             # 攻击计时器
        
        # UI相关
        self.show_health_bar = False      # 是否显示血条
        self.health_bar_timer = 0         # 血条显示计时器
        
        # 动画相关
        self.animation_frames = []        # 动画帧列表
        self.current_frame = 0            # 当前帧
        self.animation_timer = 0          # 动画计时器
        self.animation_speed = 8          # 动画速度
        
        # 奖励金币
        self.reward = 15 + actual_level * 10
        
        # 加载精灵图片
        self.load_sprite_sheet(actual_level)

    def load_sprite_sheet(self, level):
        """加载敌人的精灵表动画"""
        sprite_path = f"images/enemy{level}.png"
        if not os.path.exists(sprite_path):
            self.load_single_image(level)
            return
        try:
            sheet = pygame.image.load(sprite_path).convert_alpha()
            sheet_width = sheet.get_width()
            sheet_height = sheet.get_height()
            frame_width = sheet_width // 3  # 假设3帧动画
            frame_height = sheet_height
            scale_size = 50
            for i in range(3):
                x = i * frame_width
                y = 0
                if x + frame_width <= sheet_width:
                    frame = sheet.subsurface((x, y, frame_width, frame_height))
                    frame = pygame.transform.scale(frame, (scale_size, scale_size))
                    self.animation_frames.append(frame)
        except:
            pass
        if len(self.animation_frames) == 0:
            self.load_single_image(level)

    def load_single_image(self, level):
        """加载单张图片（备用）"""
        single_path = f"images/enemy{level}.png"
        if os.path.exists(single_path):
            try:
                img = pygame.image.load(single_path).convert_alpha()
                img = pygame.transform.scale(img, (50, 50))
                self.animation_frames.append(img)
            except:
                pass

    def update_animation(self):
        """更新动画帧"""
        if len(self.animation_frames) <= 1:
            return
        self.animation_timer += 1
        if self.animation_timer >= self.animation_speed:
            self.animation_timer = 0
            self.current_frame = (self.current_frame + 1) % len(self.animation_frames)

    def move(self):
        """移动敌人，返回是否到达终点"""
        if self.blocked:
            return False  # 被士兵阻挡无法移动
        
        # 检查是否到达终点
        if self.path_index >= len(self.path) - 1:
            return True  # 到达终点
        
        # 向下一路径点移动
        tx, ty = self.path[self.path_index + 1]
        dx = tx - self.x
        dy = ty - self.y
        dist = (dx**2 + dy**2) ** 0.5
        if dist < self.speed:
            self.path_index += 1  # 到达路径点
        else:
            self.x += dx / dist * self.speed
            self.y += dy / dist * self.speed
        return False

    def take_damage(self, damage):
        """受到伤害"""
        self.hp -= damage
        self.show_health_bar = True
        self.health_bar_timer = 60  # 显示血条60帧

    def attack_soldiers(self, soldiers):
        """攻击阻挡的士兵"""
        if not self.blocked:
            return
        self.attack_timer += 1
        if self.attack_timer >= self.attack_speed:
            for soldier in self.blocking_soldiers[:]:
                if soldier.live:
                    dist = ((self.x - soldier.x)**2 + (self.y - soldier.y)**2) ** 0.5
                    if dist < 35:
                        soldier.take_damage(self.damage)
            self.attack_timer = 0

    def draw(self, window):
        """绘制敌人"""
        if not self.live:
            return
        
        # 更新并绘制动画
        self.update_animation()
        if self.animation_frames:
            current_img = self.animation_frames[self.current_frame]
            img_rect = current_img.get_rect(center=(int(self.x), int(self.y)))
            window.blit(current_img, img_rect)
        else:
            # 备用绘制（圆形）
            pygame.draw.circle(window, self.color, (int(self.x), int(self.y)), self.radius)
        
        # 绘制血条
        if self.show_health_bar and self.hp < self.max_hp:
            self.health_bar_timer -= 1
            if self.health_bar_timer <= 0:
                self.show_health_bar = False
            bar_w = 24
            bar_h = 5
            fill = bar_w * self.hp / self.max_hp
            pygame.draw.rect(window, RED, (self.x-12, self.y-28, bar_w, bar_h))
            pygame.draw.rect(window, GREEN, (self.x-12, self.y-28, fill, bar_h))


# ===========================================================
# Soldier - 小兵类
# ===========================================================
class Soldier:
    """士兵类 - 从兵营产生，阻挡并攻击敌人"""
    
    def __init__(self, x, y, barracks):
        self.x = x
        self.y = y
        self.hp = 30                    # 生命值
        self.max_hp = 30                # 最大生命值
        self.damage = 5                 # 攻击力
        self.attack_speed = 60          # 攻击速度（帧）
        self.attack_timer = 0
        self.radius = 10
        self.color = DARK_GREEN
        self.live = True

        # 状态机
        self.state = "idle"             # idle/patrolling/chasing/fighting/returning/moving_to_deploy/dead
        self.barracks = barracks        # 所属兵营
        self.deploy_point = None        # 部署目标点
        self.patrol_center = None       # 巡逻中心点
        self.patrol_radius = 40         # 巡逻半径
        self.move_speed = 2.0           # 移动速度

        # 战斗相关
        self.target_enemy = None        # 目标敌人
        self.sight_range = 45           # 视野范围
        self.fight_range = 22           # 攻击范围
        self.respawn_timer = 0          # 复活计时器

        # 生命恢复
        self.last_damage_time = 0       # 最后受伤时间
        self.recovery_timer = 0
        self.is_recovering = False

        # 动画资源
        self.idle_img = image_manager.get_image('soldier_idle')
        self.walk_frames = image_manager.get_image('soldier_walk')
        self.attack_frames = image_manager.get_image('soldier_attack')
        self.death_imgs = [
            image_manager.get_image('soldier_death_0'),
            image_manager.get_image('soldier_death_1'),
            image_manager.get_image('soldier_death_2'),
            image_manager.get_image('soldier_death_3'),
            image_manager.get_image('soldier_death_4')
        ]
        self.has_anim = (self.idle_img is not None)
        self.image = image_manager.get_image('soldier')

        # 动画控制
        self.anim_frame = 0
        self.anim_timer = 0
        self.anim_speed = 20
        self.facing_right = True        # 面向方向
        self.death_frame = 0
        self.death_timer = 0

        # UI
        self.show_health_bar = False
        self.health_bar_timer = 0

    def distance_to(self, x, y):
        """计算到某点的距离"""
        return ((self.x - x)**2 + (self.y - y)**2) ** 0.5

    def find_nearest_enemy(self, enemies):
        """寻找最近的敌人"""
        nearest = None
        min_dist = self.sight_range
        for enemy in enemies:
            if not enemy.live:
                continue
            dist = self.distance_to(enemy.x, enemy.y)
            if dist < min_dist and not enemy.blocked:
                min_dist = dist
                nearest = enemy
        return nearest

    def move_towards(self, target_x, target_y):
        """向目标点移动"""
        dx = target_x - self.x
        dy = target_y - self.y
        dist = (dx**2 + dy**2) ** 0.5
        if dist < 3:
            return True  # 已到达
        self.x += dx / dist * self.move_speed
        self.y += dy / dist * self.move_speed
        return False

    def take_damage(self, damage):
        """受到伤害"""
        self.hp -= damage
        self.show_health_bar = True
        self.health_bar_timer = 60
        self.last_damage_time = pygame.time.get_ticks()
        self.is_recovering = False
        self.recovery_timer = 0

    def update_health_recovery(self):
        """更新生命恢复（脱战后3秒开始恢复）"""
        if self.hp >= self.max_hp:
            self.is_recovering = False
            self.recovery_timer = 0
            return
        current_time = pygame.time.get_ticks()
        # 脱战3秒后开始恢复
        if not self.is_recovering and current_time - self.last_damage_time >= 3000:
            self.is_recovering = True
            self.recovery_timer = current_time
        # 2秒内完全恢复
        if self.is_recovering:
            elapsed = current_time - self.recovery_timer
            if elapsed >= 2000:
                self.hp = self.max_hp
                self.is_recovering = False
                self.show_health_bar = False
            else:
                recovery_amount = (elapsed / 2000) * self.max_hp
                self.hp = min(self.max_hp, 30 + recovery_amount)

    def update_animation(self):
        """更新动画帧"""
        if not self.live:
            return
        self.anim_timer += 1
        if self.anim_timer >= self.anim_speed:
            self.anim_timer = 0
            self.anim_frame += 1

    def update_death_animation(self):
        """更新死亡动画"""
        self.death_timer += 1
        if self.death_timer >= 12:
            self.death_timer = 0
            self.death_frame += 1

    def update(self, enemies, all_soldiers):
        """更新士兵状态（每帧调用）"""
        # 死亡状态处理
        if self.state == "dead":
            self.update_death_animation()
            if self.death_frame >= len(self.death_imgs):
                self.death_timer += 1
                if self.death_timer >= 60:
                    self.state = "dead_wait"
                    self.death_timer = 0
                    self.live = False
            return

        if self.state == "dead_wait":
            self.death_timer += 1
            if self.death_timer >= 30:
                self.respawn()  # 复活
            return

        # 活着的状态更新
        self.update_health_recovery()
        self.update_animation()

        # 更新面向方向
        if self.target_enemy and self.target_enemy.live:
            self.facing_right = self.target_enemy.x > self.x
        elif self.state == "moving_to_deploy" and self.deploy_point:
            self.facing_right = self.deploy_point[0] > self.x
        elif self.state == "returning":
            target = self.patrol_center or (self.barracks.x, self.barracks.y)
            self.facing_right = target[0] > self.x

        # 更新血条显示
        if self.show_health_bar:
            self.health_bar_timer -= 1
            if self.health_bar_timer <= 0:
                self.show_health_bar = False

        # 状态机
        if self.state == "idle":
            self._idle_behavior(enemies)
        elif self.state == "patrolling":
            self._patrol_behavior(enemies)
        elif self.state == "chasing":
            self._chase_behavior(enemies, all_soldiers)
        elif self.state == "fighting":
            self._fight_behavior(enemies, all_soldiers)
        elif self.state == "returning":
            self._return_behavior(enemies)
        elif self.state == "moving_to_deploy":
            self._move_to_deploy_behavior(enemies)

    def _idle_behavior(self, enemies):
        """空闲行为：寻找敌人"""
        enemy = self.find_nearest_enemy(enemies)
        if enemy:
            self._start_chasing(enemy)

    def _patrol_behavior(self, enemies):
        """巡逻行为：在中心点周围随机移动"""
        enemy = self.find_nearest_enemy(enemies)
        if enemy:
            self._start_chasing(enemy)
            return
        if self.patrol_center:
            cx, cy = self.patrol_center
            if self.distance_to(cx, cy) > self.patrol_radius:
                self.move_towards(cx, cy)
            elif random.random() < 0.01:
                angle = random.uniform(0, 2 * math.pi)
                dist = random.uniform(0, self.patrol_radius)
                new_x = cx + math.cos(angle) * dist
                new_y = cy + math.sin(angle) * dist
                self.move_towards(new_x, new_y)

    def _start_chasing(self, enemy):
        """开始追击敌人"""
        self.target_enemy = enemy
        self.state = "chasing"
        enemy.blocked = True  # 阻挡敌人移动
        if self not in enemy.blocking_soldiers:
            enemy.blocking_soldiers.append(self)

    def _chase_behavior(self, enemies, all_soldiers):
        """追击行为：向敌人移动"""
        if not self.target_enemy or not self.target_enemy.live:
            self._release_enemy()
            self.target_enemy = self.find_nearest_enemy(enemies)
            if self.target_enemy:
                self._start_chasing(self.target_enemy)
            else:
                self.state = "returning"
            return
        dist = self.distance_to(self.target_enemy.x, self.target_enemy.y)
        if dist < self.fight_range:
            self.state = "fighting"  # 进入战斗
            self.anim_frame = 0
            self.anim_timer = 0
        else:
            self.move_towards(self.target_enemy.x, self.target_enemy.y)

    def _fight_behavior(self, enemies, all_soldiers):
        """战斗行为：攻击敌人"""
        if not self.target_enemy or not self.target_enemy.live:
            self._release_enemy()
            self.target_enemy = self.find_nearest_enemy(enemies)
            if self.target_enemy:
                self._start_chasing(self.target_enemy)
            else:
                self.state = "returning"
            return
        dist = self.distance_to(self.target_enemy.x, self.target_enemy.y)
        if dist > self.fight_range * 2:
            self.state = "chasing"
            return

        # 攻击动画和伤害判定
        self.anim_timer += 1
        if self.anim_timer >= self.anim_speed:
            self.anim_timer = 0
            self.anim_frame += 1

            # 攻击动画中间帧造成伤害
            if self.attack_frames and self.anim_frame % len(self.attack_frames) == 1:
                self.target_enemy.take_damage(self.damage)
                self.take_damage(random.uniform(1, 3))  # 受到反击伤害

            # 动画结束
            if self.attack_frames and self.anim_frame >= len(self.attack_frames):
                self.anim_frame = 0
                self.state = "idle"
                self.attack_timer = 0
                self._release_enemy()

            # 死亡检查
            if self.hp <= 0:
                self._release_enemy()
                self.hp = 0
                self.target_enemy = None
                self.state = "dead"
                self.death_frame = 0
                self.death_timer = 0

    def _release_enemy(self):
        """释放阻挡的敌人"""
        if self.target_enemy and self in self.target_enemy.blocking_soldiers:
            self.target_enemy.blocking_soldiers.remove(self)
            if len(self.target_enemy.blocking_soldiers) == 0:
                self.target_enemy.blocked = False

    def _return_behavior(self, enemies):
        """返回行为：回到巡逻点"""
        enemy = self.find_nearest_enemy(enemies)
        if enemy:
            self._start_chasing(enemy)
            return
        target = self.patrol_center or (self.barracks.x, self.barracks.y)
        if self.move_towards(target[0], target[1]):
            self.state = "idle"

    def _move_to_deploy_behavior(self, enemies):
        """移动到部署点行为"""
        if not self.deploy_point:
            self.state = "idle"
            return
        enemy = self.find_nearest_enemy(enemies)
        if enemy:
            self._start_chasing(enemy)
            return
        if self.move_towards(self.deploy_point[0], self.deploy_point[1]):
            self.patrol_center = (self.x, self.y)
            self.deploy_point = None
            self.state = "idle"

    def respawn(self):
        """复活士兵"""
        if self.barracks:
            road_point = self._find_nearby_road_point()
            if road_point:
                self.x = road_point[0]
                self.y = road_point[1]
            else:
                self.x = self.barracks.x + random.randint(-30, 30)
                self.y = self.barracks.y + random.randint(-30, 30)
        
        self.hp = self.max_hp
        self.live = True
        self.target_enemy = None
        self.respawn_timer = 0
        self.is_recovering = False
        self.recovery_timer = 0
        self.last_damage_time = pygame.time.get_ticks()
        self.death_frame = 0
        self.death_timer = 0
        self.anim_frame = 0
        self.anim_timer = 0
        
        if hasattr(self, 'target_enemy') and self.target_enemy:
            self._release_enemy()
        
        # 设置部署点
        if self.barracks and self.barracks.deploy_point:
            self.deploy_point = (self.barracks.deploy_point[0] + random.randint(-20, 20),
                                 self.barracks.deploy_point[1] + random.randint(-20, 20))
            self.state = "moving_to_deploy"
        else:
            self.deploy_point = None
            self.patrol_center = (self.x, self.y)
            self.state = "idle"

    def _find_nearby_road_point(self):
        """寻找附近的道路点用于重生"""
        for cx, cy in ROAD1_CENTER:
            dist = ((self.barracks.x - cx)**2 + (self.barracks.y - cy)**2)**0.5
            if dist < 200:
                offset_y = random.uniform(-35, 35)
                return (cx, cy + offset_y)
        for road in [ROAD2_UP_CENTER, ROAD2_DOWN_CENTER]:
            for cx, cy in road:
                dist = ((self.barracks.x - cx)**2 + (self.barracks.y - cy)**2)**0.5
                if dist < 200:
                    offset_y = random.uniform(-35, 35)
                    return (cx, cy + offset_y)
        return None

    def draw(self, window):
        """绘制士兵"""
        # 死亡等待状态不绘制
        if self.state == "dead_wait":
            return

        # 绘制死亡动画
        if self.state == "dead":
            if self.death_frame < len(self.death_imgs) and self.death_imgs[self.death_frame]:
                img = self.death_imgs[self.death_frame]
            else:
                if self.death_imgs and self.death_imgs[-1]:
                    img = self.death_imgs[-1]
            if not self.facing_right:
                img = pygame.transform.flip(img, True, False)
            img_rect = img.get_rect(center=(int(self.x), int(self.y)))
            window.blit(img, img_rect)
            return

        # 绘制活着的士兵
        if self.has_anim:
            img = self.idle_img

            if self.state == "idle":
                img = self.idle_img
            elif self.state == "fighting":
                if self.attack_frames:
                    idx = self.anim_frame % len(self.attack_frames)
                    img = self.attack_frames[idx]
            elif self.state in ["chasing", "patrolling", "moving_to_deploy", "returning"]:
                if self.walk_frames:
                    idx = self.anim_frame % len(self.walk_frames)
                    img = self.walk_frames[idx]

            if img:
                if not self.facing_right:
                    img = pygame.transform.flip(img, True, False)
                img_rect = img.get_rect(center=(int(self.x), int(self.y)))
                window.blit(img, img_rect)
        else:
            # 备用绘制
            if self.image:
                img_rect = self.image.get_rect(center=(int(self.x), int(self.y)))
                window.blit(self.image, img_rect)
            else:
                pygame.draw.circle(window, self.color, (int(self.x), int(self.y)), self.radius)

        # 绘制血条
        if self.show_health_bar and self.hp < self.max_hp and self.state not in ["dead", "dead_wait"]:
            self.health_bar_timer -= 1
            if self.health_bar_timer <= 0:
                self.show_health_bar = False
            bar_w = 20
            bar_h = 3
            fill = bar_w * self.hp / self.max_hp
            pygame.draw.rect(window, RED, (self.x-10, self.y-18, bar_w, bar_h))
            pygame.draw.rect(window, GREEN, (self.x-10, self.y-18, fill, bar_h))


# ===========================================================
# BaseTower - 防御塔基类
# ===========================================================
class BaseTower:
    """防御塔基类 - 所有塔的父类"""
    
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.range = 130          # 攻击范围
        self.damage = 10          # 攻击力
        self.fire_rate = 30       # 攻击速度（帧）
        self.timer = 0            # 攻击计时器
        self.cost = 50            # 建造花费
        self.color = BLUE         # 颜色（备用）
        self.tower_type = "base"  # 类型标识
        self.image = None         # 塔图片
        self.attack_effect = []   # 攻击特效列表

    def attack(self, enemies):
        """攻击敌人（子类需重写）"""
        pass

    def draw(self, window):
        """绘制塔"""
        mouse_pos = pygame.mouse.get_pos()
        # 鼠标悬停时显示攻击范围
        if ((mouse_pos[0] - self.x)**2 + (mouse_pos[1] - self.y)**2)**0.5 < 25:
            pygame.draw.circle(window, GRAY, (self.x, self.y), self.range, 1)
        if self.image:
            img_rect = self.image.get_rect(center=(self.x, self.y))
            window.blit(self.image, img_rect)
        else:
            pygame.draw.circle(window, self.color, (self.x, self.y), 18)


# ===========================================================
# ArrowTower - 箭塔
# ===========================================================
class ArrowTower(BaseTower):
    """箭塔 - 快速攻击，低伤害，长射程"""
    
    def __init__(self, x, y):
        super().__init__(x, y)
        self.damage = 8                    # 伤害
        self.fire_rate = 33                # 攻击速度
        self.range = 280                   # 射程（最远）
        self.cost = 50                     # 造价
        self.color = GREEN
        self.tower_type = "arrow"

        # 图片资源
        self.base_img = image_manager.get_image('arrow_base')
        self.archer_imgs = {
            'idle': image_manager.get_image('archer_idle'),
            'drawing': image_manager.get_image('archer_draw'),
            'shooting': image_manager.get_image('archer_shoot'),
            'recovering': image_manager.get_image('archer_recover')
        }
        self.has_archer = (self.base_img is not None and 
                           self.archer_imgs['idle'] is not None and
                           self.archer_imgs['drawing'] is not None and
                           self.archer_imgs['shooting'] is not None and
                           self.archer_imgs['recovering'] is not None)
        if not self.has_archer:
            self.image = image_manager.get_image('arrow', (36, 36))

        # 特效
        self.arrow_frames = image_manager.get_image('arrow_frames')
        self.explosion_imgs = [
            image_manager.get_image('explosion_1'),
            image_manager.get_image('explosion_2'),
            image_manager.get_image('explosion_3')
        ]

        # 动画状态机
        self.archer_state = "idle"          # idle/drawing/shooting/recovering
        self.state_timer = 0
        self.state_durations = {
            'drawing': 8,    # 拉弓时间
            'shooting': 3,   # 射击时间
            'recovering': 8  # 恢复时间
        }

        # 子弹和特效
        self.projectiles = []   # 飞行中的箭矢
        self.explosions = []    # 爆炸特效

    def attack(self, enemies):
        """攻击逻辑"""
        # 更新子弹和特效
        self._update_projectiles(enemies)
        self._update_explosions()

        # 动画状态处理
        if self.archer_state != "idle":
            self._update_archer_animation()
            return

        # 寻找目标并攻击
        self.timer += 1
        if self.timer >= self.fire_rate:
            target = self._find_target(enemies)
            if target:
                self.timer = 0
                self.archer_state = "drawing"
                self.state_timer = self.state_durations['drawing']
                self._target_enemy = target

    def _find_target(self, enemies):
        """寻找射程内的敌人"""
        for e in enemies:
            if not e.live:
                continue
            dis = ((self.x - e.x)**2 + (self.y - e.y)**2)**0.5
            if dis < self.range:
                return e
        return None

    def _update_archer_animation(self):
        """更新弓箭手动画"""
        self.state_timer -= 1
        if self.state_timer <= 0:
            if self.archer_state == "drawing":
                self.archer_state = "shooting"
                self.state_timer = self.state_durations['shooting']
                if hasattr(self, '_target_enemy') and self._target_enemy and self._target_enemy.live:
                    self._spawn_arrow(self._target_enemy)
            elif self.archer_state == "shooting":
                self.archer_state = "recovering"
                self.state_timer = self.state_durations['recovering']
            elif self.archer_state == "recovering":
                self.archer_state = "idle"
                self.state_timer = 0
                if hasattr(self, '_target_enemy'):
                    del self._target_enemy

    def _spawn_arrow(self, target):
        """生成箭矢（贝塞尔曲线轨迹）"""
        start_x = self.x
        start_y = self.y - 30
        target_x = target.x
        target_y = target.y
        # 控制点（抛物线效果）
        mid_x = (start_x + target_x) / 2
        mid_y = min(start_y, target_y) - 120

        self.projectiles.append({
            'start': (start_x, start_y),
            'end': (target_x, target_y),
            'control': (mid_x, mid_y),
            'progress': 0.0,
            'speed': 0.04,
            'target': target,
            'current_frame': 0,
            'frame_timer': 0
        })

    def _update_projectiles(self, enemies):
        """更新飞行中的箭矢"""
        for proj in self.projectiles[:]:
            proj['progress'] += proj['speed']
            proj['frame_timer'] += 1
            
            # 更新动画帧
            if proj['frame_timer'] >= 5:
                proj['frame_timer'] = 0
                if self.arrow_frames:
                    proj['current_frame'] = (proj['current_frame'] + 1) % len(self.arrow_frames)

            # 箭矢到达目标
            if proj['progress'] >= 1.0:
                target = proj['target']
                if target and target.live:
                    target.take_damage(self.damage)
                    self.explosions.append({
                        'x': target.x,
                        'y': target.y,
                        'timer': 15,
                        'frame': 0
                    })
                self.projectiles.remove(proj)

    def _update_explosions(self):
        """更新爆炸特效"""
        for exp in self.explosions[:]:
            exp['timer'] -= 1
            if exp['timer'] % 5 == 0:
                exp['frame'] += 1
            if exp['timer'] <= 0:
                self.explosions.remove(exp)

    def _bezier_point(self, t, p0, p1, p2):
        """贝塞尔曲线计算"""
        x = (1-t)**2 * p0[0] + 2*(1-t)*t * p1[0] + t**2 * p2[0]
        y = (1-t)**2 * p0[1] + 2*(1-t)*t * p1[1] + t**2 * p2[1]
        return x, y

    def draw(self, window):
        """绘制箭塔"""
        # 显示攻击范围
        mouse_pos = pygame.mouse.get_pos()
        if ((mouse_pos[0] - self.x)**2 + (mouse_pos[1] - self.y)**2)**0.5 < 25:
            pygame.draw.circle(window, GRAY, (self.x, self.y), self.range, 1)

        # 绘制塔基和弓箭手
        if self.has_archer:
            base_rect = self.base_img.get_rect(center=(self.x, self.y))
            window.blit(self.base_img, base_rect)

            archer_img = self.archer_imgs[self.archer_state]
            if archer_img:
                archer_rect = archer_img.get_rect(midbottom=(self.x, self.y - 20))
                window.blit(archer_img, archer_rect)
        else:
            if self.image:
                img_rect = self.image.get_rect(center=(self.x, self.y))
                window.blit(self.image, img_rect)

        # 绘制飞行中的箭矢
        for proj in self.projectiles:
            t = proj['progress']
            px, py = self._bezier_point(t, proj['start'], proj['control'], proj['end'])
            if self.arrow_frames and proj['current_frame'] < len(self.arrow_frames):
                arrow_img = self.arrow_frames[proj['current_frame']]
                if t < 0.99:
                    next_t = min(t + 0.01, 1.0)
                    nx, ny = self._bezier_point(next_t, proj['start'], proj['control'], proj['end'])
                    angle = math.degrees(math.atan2(ny - py, nx - px))
                    rotated = pygame.transform.rotate(arrow_img, -angle)
                    rotated_rect = rotated.get_rect(center=(int(px), int(py)))
                    window.blit(rotated, rotated_rect)
                else:
                    arrow_rect = arrow_img.get_rect(center=(int(px), int(py)))
                    window.blit(arrow_img, arrow_rect)

        # 绘制爆炸特效
        for exp in self.explosions:
            frame_idx = min(exp['frame'], 2)
            if frame_idx < len(self.explosion_imgs) and self.explosion_imgs[frame_idx]:
                exp_img = self.explosion_imgs[frame_idx]
                alpha = int(255 * (exp['timer'] / 15))
                if alpha > 0:
                    exp_copy = exp_img.copy()
                    exp_copy.set_alpha(alpha)
                    exp_rect = exp_copy.get_rect(center=(int(exp['x']), int(exp['y'])))
                    window.blit(exp_copy, exp_rect)


# ===========================================================
# MageTower - 法师塔
# ===========================================================
class MageTower(BaseTower):
    """法师塔 - 高伤害，慢攻速，中等射程"""
    
    def __init__(self, x, y):
        super().__init__(x, y)
        self.damage = 35                   # 高伤害
        self.fire_rate = 50                # 慢攻速
        self.range = 182                   # 中射程
        self.cost = 80
        self.color = PURPLE
        self.tower_type = "mage"

        # 图片资源
        self.base_img = image_manager.get_image('mage_base')
        self.mage_imgs = {
            'idle': image_manager.get_image('mage_idle'),
            'cast': image_manager.get_image('mage_cast')
        }
        self.projectile_img = image_manager.get_image('mage_projectile')
        self.hit_imgs = [
            image_manager.get_image('mage_hit_1'),
            image_manager.get_image('mage_hit_2')
        ]

        self.has_mage = (self.base_img is not None and 
                         self.mage_imgs['idle'] is not None and
                         self.mage_imgs['cast'] is not None and
                         len(self.mage_imgs['cast']) >= 2)
        if not self.has_mage:
            self.image = image_manager.get_image('mage', (36, 36))

        # 动画状态
        self.mage_state = "idle"
        self.cast_frame = 0
        self.state_timer = 0
        self.state_durations = {
            'cast_0': 8,     # 吟唱第一阶段
            'cast_1': 4,     # 吟唱第二阶段（发射）
            'recovering': 8  # 恢复
        }

        self.projectiles = []   # 飞行中的法术弹
        self.hit_effects = []   # 命中特效

    def attack(self, enemies):
        """攻击逻辑"""
        self._update_projectiles(enemies)
        self._update_hit_effects()

        if self.mage_state != "idle":
            self._update_mage_animation()
            return

        self.timer += 1
        if self.timer >= self.fire_rate:
            target = self._find_target(enemies)
            if target:
                self.timer = 0
                self.mage_state = "casting"
                self.cast_frame = 0
                self.state_timer = self.state_durations['cast_0']
                self._target_enemy = target

    def _find_target(self, enemies):
        """寻找射程内的敌人"""
        for e in enemies:
            if not e.live:
                continue
            dis = ((self.x - e.x)**2 + (self.y - e.y)**2)**0.5
            if dis < self.range:
                return e
        return None

    def _update_mage_animation(self):
        """更新法师动画"""
        self.state_timer -= 1
        if self.state_timer <= 0:
            if self.mage_state == "casting":
                if self.cast_frame == 0:
                    self.cast_frame = 1
                    self.state_timer = self.state_durations['cast_1']
                    if hasattr(self, '_target_enemy') and self._target_enemy and self._target_enemy.live:
                        self._spawn_projectile(self._target_enemy)
                else:
                    self.mage_state = "recovering"
                    self.state_timer = self.state_durations['recovering']
            elif self.mage_state == "recovering":
                self.mage_state = "idle"
                self.state_timer = 0
                self.cast_frame = 0
                if hasattr(self, '_target_enemy'):
                    del self._target_enemy

    def _spawn_projectile(self, target):
        """生成法术弹"""
        self.projectiles.append({
            'x': self.x,
            'y': self.y - 25,
            'target': target,
            'speed': 8.0,
            'angle': 0
        })

    def _update_projectiles(self, enemies):
        """更新飞行中的法术弹"""
        for proj in self.projectiles[:]:
            target = proj['target']
            if not target or not target.live:
                self.projectiles.remove(proj)
                continue

            dx = target.x - proj['x']
            dy = target.y - proj['y']
            dist = (dx**2 + dy**2)**0.5

            if dist < proj['speed']:
                target.take_damage(self.damage)
                self.hit_effects.append({
                    'x': target.x,
                    'y': target.y,
                    'timer': 16,
                    'frame': 0
                })
                self.projectiles.remove(proj)
            else:
                proj['x'] += dx / dist * proj['speed']
                proj['y'] += dy / dist * proj['speed']
                proj['angle'] = math.degrees(math.atan2(-dy, dx))

    def _update_hit_effects(self):
        """更新命中特效"""
        for eff in self.hit_effects[:]:
            eff['timer'] -= 1
            if eff['timer'] <= 8:
                eff['frame'] = 1
            if eff['timer'] <= 0:
                self.hit_effects.remove(eff)

    def draw(self, window):
        """绘制法师塔"""
        mouse_pos = pygame.mouse.get_pos()
        if ((mouse_pos[0] - self.x)**2 + (mouse_pos[1] - self.y)**2)**0.5 < 25:
            pygame.draw.circle(window, GRAY, (self.x, self.y), self.range, 1)

        if self.has_mage:
            base_rect = self.base_img.get_rect(center=(self.x, self.y))
            window.blit(self.base_img, base_rect)

            if self.mage_state == "idle" or self.mage_state == "recovering":
                mage_img = self.mage_imgs['idle']
            else:
                cast_frames = self.mage_imgs['cast']
                mage_img = cast_frames[self.cast_frame]

            if mage_img:
                mage_rect = mage_img.get_rect(midbottom=(self.x, self.y - 18))
                window.blit(mage_img, mage_rect)
        else:
            if self.image:
                img_rect = self.image.get_rect(center=(self.x, self.y))
                window.blit(self.image, img_rect)

        # 绘制飞行中的法术弹
        for proj in self.projectiles:
            if self.projectile_img:
                rotated = pygame.transform.rotate(self.projectile_img, proj['angle'])
                proj_rect = rotated.get_rect(center=(int(proj['x']), int(proj['y'])))
                window.blit(rotated, proj_rect)
            else:
                pygame.draw.circle(window, ORANGE, (int(proj['x']), int(proj['y'])), 8)
                pygame.draw.circle(window, YELLOW, (int(proj['x']), int(proj['y'])), 5)

        # 绘制命中特效
        for eff in self.hit_effects:
            frame_idx = eff['frame']
            if frame_idx < len(self.hit_imgs) and self.hit_imgs[frame_idx]:
                eff_img = self.hit_imgs[frame_idx]
                alpha = int(255 * (eff['timer'] / 16))
                if alpha > 0:
                    eff_copy = eff_img.copy()
                    eff_copy.set_alpha(alpha)
                    eff_rect = eff_copy.get_rect(center=(int(eff['x']), int(eff['y'])))
                    window.blit(eff_copy, eff_rect)


# ===========================================================
# CannonTower - 炮塔
# ===========================================================
class CannonTower(BaseTower):
    """炮塔 - 范围伤害，中等攻速"""
    
    def __init__(self, x, y):
        super().__init__(x, y)
        self.damage = 18                   # 伤害
        self.fire_rate = 55                # 攻速
        self.range = 154                   # 射程
        self.cost = 100
        self.color = ORANGE
        self.tower_type = "cannon"
        self.splash_radius = 70            # 溅射半径

        # 图片资源
        self.base_img = image_manager.get_image('cannon_base')
        self.cannon_imgs = {
            'idle': image_manager.get_image('cannon_idle'),
            'shoot_0': image_manager.get_image('cannon_shoot_0'),
            'shoot_1': image_manager.get_image('cannon_shoot_1')
        }
        self.projectile_img = image_manager.get_image('cannon_shoot_1')
        self.hit_imgs = [
            image_manager.get_image('cannon_hit_0'),
            image_manager.get_image('cannon_hit_1'),
            image_manager.get_image('cannon_hit_2')
        ]
        self.has_cannon = (self.base_img is not None and
                           self.cannon_imgs['idle'] is not None and
                           self.cannon_imgs['shoot_0'] is not None and
                           self.cannon_imgs['shoot_1'] is not None)
        if not self.has_cannon:
            self.image = image_manager.get_image('cannon', (36, 36))

        # 动画状态
        self.cannon_state = "idle"
        self.shoot_frame = 0
        self.state_timer = 0
        self.state_durations = {
            'shoot_0': 6,    # 发射第一阶段
            'shoot_1': 4,    # 发射第二阶段（炮弹飞出）
            'recovering': 8  # 恢复
        }

        self.projectiles = []   # 飞行中的炮弹
        self.hit_effects = []   # 爆炸特效

    def attack(self, enemies):
        """攻击逻辑"""
        self._update_projectiles(enemies)
        self._update_hit_effects()

        if self.cannon_state != "idle":
            self._update_cannon_animation()
            return

        self.timer += 1
        if self.timer >= self.fire_rate:
            target = self._find_target(enemies)
            if target:
                self.timer = 0
                self.cannon_state = "shooting"
                self.shoot_frame = 0
                self.state_timer = self.state_durations['shoot_0']
                self._target_enemy = target

    def _find_target(self, enemies):
        """寻找射程内的敌人"""
        for e in enemies:
            if not e.live:
                continue
            dis = ((self.x - e.x)**2 + (self.y - e.y)**2)**0.5
            if dis < self.range:
                return e
        return None

    def _update_cannon_animation(self):
        """更新炮塔动画"""
        self.state_timer -= 1
        if self.state_timer <= 0:
            if self.cannon_state == "shooting":
                if self.shoot_frame == 0:
                    self.shoot_frame = 1
                    self.state_timer = self.state_durations['shoot_1']
                    if hasattr(self, '_target_enemy') and self._target_enemy and self._target_enemy.live:
                        self._spawn_projectile(self._target_enemy)
                else:
                    self.cannon_state = "recovering"
                    self.state_timer = self.state_durations['recovering']
            elif self.cannon_state == "recovering":
                self.cannon_state = "idle"
                self.state_timer = 0
                self.shoot_frame = 0
                if hasattr(self, '_target_enemy'):
                    del self._target_enemy

    def _spawn_projectile(self, target):
        """生成炮弹（抛物线轨迹）"""
        start_x = self.x + 10
        start_y = self.y + 25
        target_x = target.x
        target_y = target.y
        # 控制点（高抛物线）
        mid_x = (start_x + target_x) / 2
        mid_y = min(start_y, target_y) - 200

        self.projectiles.append({
            'start': (start_x, start_y),
            'end': (target_x, target_y),
            'control': (mid_x, mid_y),
            'progress': 0.0,
            'speed': 0.05,
            'target': target,
            'angle': 0
        })

    def _update_projectiles(self, enemies):
        """更新飞行中的炮弹"""
        for proj in self.projectiles[:]:
            proj['progress'] += proj['speed']

            if proj['progress'] >= 1.0:
                target = proj['target']
                if target and target.live:
                    # 单体伤害
                    target.take_damage(self.damage)
                    # 溅射伤害
                    for e in enemies:
                        if not e.live:
                            continue
                        d = ((target.x - e.x)**2 + (target.y - e.y)**2)**0.5
                        if d < self.splash_radius and e != target:
                            e.take_damage(self.damage * 0.6)
                    # 爆炸特效
                    self.hit_effects.append({
                        'x': target.x,
                        'y': target.y,
                        'timer': 20,
                        'frame': 0
                    })
                self.projectiles.remove(proj)

    def _bezier_point(self, t, p0, p1, p2):
        """贝塞尔曲线计算"""
        x = (1-t)**2 * p0[0] + 2*(1-t)*t * p1[0] + t**2 * p2[0]
        y = (1-t)**2 * p0[1] + 2*(1-t)*t * p1[1] + t**2 * p2[1]
        return x, y

    def _update_hit_effects(self):
        """更新爆炸特效"""
        for eff in self.hit_effects[:]:
            eff['timer'] -= 1
            if eff['timer'] <= 12:
                eff['frame'] = 1
            if eff['timer'] <= 6:
                eff['frame'] = 2
            if eff['timer'] <= 0:
                self.hit_effects.remove(eff)

    def draw(self, window):
        """绘制炮塔"""
        mouse_pos = pygame.mouse.get_pos()
        if ((mouse_pos[0] - self.x)**2 + (mouse_pos[1] - self.y)**2)**0.5 < 25:
            pygame.draw.circle(window, GRAY, (self.x, self.y), self.range, 1)

        if self.has_cannon:
            base_rect = self.base_img.get_rect(center=(self.x, self.y))
            window.blit(self.base_img, base_rect)

            if self.cannon_state == "idle" or self.cannon_state == "recovering":
                cannon_img = self.cannon_imgs['idle']
            elif self.cannon_state == "shooting":
                if self.shoot_frame == 0:
                    cannon_img = self.cannon_imgs['shoot_0']
                else:
                    cannon_img = self.cannon_imgs['shoot_1']

            if cannon_img:
                cannon_rect = cannon_img.get_rect(midbottom=(self.x + 10, self.y + 25))
                window.blit(cannon_img, cannon_rect)
        else:
            if self.image:
                img_rect = self.image.get_rect(center=(self.x, self.y))
                window.blit(self.image, img_rect)

        # 绘制飞行中的炮弹
        for proj in self.projectiles:
            t = proj['progress']
            px, py = self._bezier_point(t, proj['start'], proj['control'], proj['end'])
            if self.projectile_img:
                next_t = min(t + 0.01, 1.0)
                nx, ny = self._bezier_point(next_t, proj['start'], proj['control'], proj['end'])
                angle = math.degrees(math.atan2(-(ny - py), nx - px)) + 180
                rotated = pygame.transform.rotate(self.projectile_img, angle)
                rotated_rect = rotated.get_rect(center=(int(px), int(py)))
                window.blit(rotated, rotated_rect)
            else:
                pygame.draw.circle(window, (100, 100, 100), (int(px), int(py)), 6)
                pygame.draw.circle(window, YELLOW, (int(px), int(py)), 4)

        # 绘制爆炸特效
        for eff in self.hit_effects:
            frame_idx = min(eff['frame'], 2)
            if frame_idx < len(self.hit_imgs) and self.hit_imgs[frame_idx]:
                eff_img = self.hit_imgs[frame_idx]
                alpha = int(255 * (eff['timer'] / 20))
                if alpha > 0:
                    eff_copy = eff_img.copy()
                    eff_copy.set_alpha(alpha)
                    eff_rect = eff_copy.get_rect(center=(int(eff['x']), int(eff['y'])))
                    window.blit(eff_copy, eff_rect)


# ===========================================================
# BarracksTower - 兵营
# ===========================================================
class BarracksTower(BaseTower):
    """兵营 - 召唤士兵阻挡敌人"""
    
    def __init__(self, x, y):
        super().__init__(x, y)
        self.cost = 120
        self.color = BLUE
        self.tower_type = "barracks"
        self.soldiers = []                    # 士兵列表
        self.max_soldiers = 3                 # 最大士兵数
        self.spawn_timer = 0                  # 生成计时器
        self.deploy_point = None              # 部署目标点
        self.deploy_line_timer = 0            # 部署线显示计时器
        self.initial_spawn_done = False       # 是否已完成初始生成
        self.base_img = image_manager.get_image('barracks_base')
        self.image = image_manager.get_image('barracks', (40, 40))
        self.deploy_range = 130               # 部署范围
        self.show_range = False               # 是否显示范围

    def initial_spawn(self):
        """初始生成所有士兵"""
        if not self.initial_spawn_done:
            for _ in range(self.max_soldiers):
                road_point = self._find_nearby_road_point()
                if road_point:
                    soldier = Soldier(road_point[0], road_point[1], self)
                    soldier.patrol_center = (road_point[0], road_point[1])
                else:
                    soldier = Soldier(self.x + random.randint(-30, 30), self.y + random.randint(-30, 30), self)
                    soldier.patrol_center = (soldier.x, soldier.y)
                soldier.state = "idle"
                self.soldiers.append(soldier)
            self.initial_spawn_done = True

    def _find_nearby_road_point(self):
        """寻找附近的道路点"""
        for cx, cy in ROAD1_CENTER:
            dist = ((self.x - cx)**2 + (self.y - cy)**2)**0.5
            if dist < 200:
                offset_y = random.uniform(-35, 35)
                return (cx, cy + offset_y)
        for road in [ROAD2_UP_CENTER, ROAD2_DOWN_CENTER]:
            for cx, cy in road:
                dist = ((self.x - cx)**2 + (self.y - cy)**2)**0.5
                if dist < 200:
                    offset_y = random.uniform(-35, 35)
                    return (cx, cy + offset_y)
        return None

    def spawn_soldier(self):
        """生成一个士兵"""
        if len(self.soldiers) < self.max_soldiers:
            road_point = self._find_nearby_road_point()
            if road_point:
                soldier = Soldier(road_point[0], road_point[1], self)
                soldier.patrol_center = (road_point[0], road_point[1])
            else:
                soldier = Soldier(self.x + random.randint(-30, 30), self.y + random.randint(-30, 30), self)
                soldier.patrol_center = (soldier.x, soldier.y)
            if self.deploy_point:
                soldier.deploy_point = (self.deploy_point[0] + random.randint(-20, 20),
                                        self.deploy_point[1] + random.randint(-20, 20))
                soldier.state = "moving_to_deploy"
            else:
                soldier.state = "idle"
            self.soldiers.append(soldier)

    def start_deploy(self):
        """开始部署模式"""
        self.show_range = True
        self.range_timer = 60

    def deploy_soldiers(self, target_x, target_y):
        """部署士兵到目标点"""
        self.show_range = True
        self.range_timer = 60
        dist = ((self.x - target_x)**2 + (self.y - target_y)**2) ** 0.5
        if dist > self.deploy_range:
            self.deploy_out_of_range = True
            self.deploy_range_timer = 60
            return
        self.deploy_out_of_range = False
        self.deploy_point = (target_x, target_y)
        self.deploy_line_timer = 120
        for soldier in self.soldiers:
            if soldier.live and soldier.state != "dead" and soldier.state != "dead_wait":
                if soldier.target_enemy:
                    soldier._release_enemy()
                    soldier.target_enemy = None
                offset_x = random.randint(-25, 25)
                offset_y = random.randint(-25, 25)
                soldier.deploy_point = (target_x + offset_x, target_y + offset_y)
                soldier.state = "moving_to_deploy"

    def update_soldiers(self, enemies):
        """更新所有士兵"""
        # 更新计时器
        if self.deploy_line_timer > 0:
            self.deploy_line_timer -= 1
        if self.show_range:
            self.range_timer -= 1
            if self.range_timer <= 0:
                self.show_range = False
        if hasattr(self, 'deploy_range_timer') and self.deploy_range_timer > 0:
            self.deploy_range_timer -= 1
        
        # 补充死亡士兵
        alive_count = sum(1 for s in self.soldiers if s.live and s.state not in ["dead", "dead_wait"])
        if alive_count < self.max_soldiers:
            self.spawn_timer += 1
            if self.spawn_timer >= 150:
                self.spawn_soldier()
                self.spawn_timer = 0
        
        # 更新每个士兵
        for soldier in self.soldiers:
            soldier.update(enemies, [s for s in self.soldiers if s.state not in ["dead", "dead_wait"]])
            soldier.draw(MainGame.window)

    def draw(self, window):
        """绘制兵营"""
        mouse_pos = pygame.mouse.get_pos()
        if ((mouse_pos[0] - self.x)**2 + (mouse_pos[1] - self.y)**2)**0.5 < 25:
            pygame.draw.circle(window, GRAY, (self.x, self.y), self.deploy_range, 1)

        # 绘制兵营建筑
        if self.base_img:
            base_rect = self.base_img.get_rect(center=(self.x, self.y))
            window.blit(self.base_img, base_rect)
        elif self.image:
            img_rect = self.image.get_rect(center=(self.x, self.y))
            window.blit(self.image, img_rect)
        else:
            pygame.draw.circle(window, self.color, (self.x, self.y), 18)

        # 显示部署范围
        if self.show_range:
            pygame.draw.circle(window, GRAY, (self.x, self.y), self.deploy_range, 1)
        
        # 显示超出范围警告
        if hasattr(self, 'deploy_out_of_range') and self.deploy_out_of_range and hasattr(self, 'deploy_range_timer') and self.deploy_range_timer > 0:
            font = pygame.font.Font(None, 20)
            warn_text = font.render("超出调集范围！", True, RED)
            text_rect = warn_text.get_rect(center=(self.x, self.y - 35))
            window.blit(warn_text, text_rect)
        
        # 显示存活士兵数量
        alive_count = sum(1 for s in self.soldiers if s.live)
        for i in range(alive_count):
            pygame.draw.circle(window, DARK_GREEN, (self.x - 10 + i * 10, self.y - 15), 3)
        
        # 绘制部署线
        if self.deploy_point and self.deploy_line_timer > 0:
            pygame.draw.line(window, YELLOW, (self.x, self.y), self.deploy_point, 2)
            pygame.draw.circle(window, YELLOW, self.deploy_point, 8, 2)


# ===========================================================
# MainGame - 主游戏类
# ===========================================================
class MainGame:
    """主游戏类 - 游戏逻辑和流程控制"""
    window = None  # 窗口对象（类变量）
    
    def __init__(self):
        pygame.init()
        MainGame.window = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Kingdom Defense - 塔防游戏")
        self.clock = pygame.time.Clock()
        self.cached_background = None
        image_manager.load_all_images()
        self.spawn_buttons = []
        self.reset_game()

    def reset_game(self):
        """重置游戏状态"""
        self.cur_level = 1          # 当前关卡
        self.gold = 300              # 初始金币
        self.hp = 10                 # 基地生命值
        self.enemies = []            # 敌人列表
        self.towers = []             # 塔列表
        self.enemy_timer = 0
        self.enemy_spawn_rate = 100
        self.game_over = False       # 游戏结束
        self.win = False             # 胜利
        self.tower_spots = []        # 塔位列表
        self.spawn_buttons = []      # 出怪按钮列表
        
        # 波次系统
        self.current_wave = 1        # 当前波次
        self.total_waves = 15        # 总波次
        self.wave_data = None
        self.wave_active = False     # 波次进行中
        self.wave_preparation = False # 准备阶段
        self.wave_ready = True       # 波次就绪（可点击）
        self.wave_prep_timer = 0
        self.wave_complete_timer = 0
        self.enemies_spawned_in_wave = 0   # 本波已生成敌人数
        self.enemies_to_spawn_in_wave = 0  # 本波需要生成的总敌人数
        self.wave_clear_timer = 0
        self.current_config_index = 0      # 当前配置索引
        self.current_config_spawned = 0    # 当前配置已生成数
        self.config_spawn_timer = 0        # 配置生成计时器

    def init_wave_system(self):
        """初始化波次系统"""
        self.wave_data = WaveData(self.current_wave, self.total_waves)
        self.calculate_wave_enemies()
    
    def calculate_wave_enemies(self):
        """计算本波敌人总数"""
        total = 0
        for config in self.wave_data.enemy_configs:
            total += config['count']
        self.enemies_to_spawn_in_wave = total
        self.enemies_spawned_in_wave = 0
        self.current_config_index = 0
        self.current_config_spawned = 0
        self.config_spawn_timer = 0
    
    def trigger_wave(self):
        """手动触发下一波"""
        if self.wave_ready and not self.wave_active and not self.game_over and not self.win:
            self.wave_data = WaveData(self.current_wave, self.total_waves)
            self.calculate_wave_enemies()
            self.wave_active = True
            self.wave_preparation = True
            self.wave_prep_timer = self.wave_data.preparation_time
            self.wave_ready = False
            self.wave_clear_timer = 0
    
    def show_wave_announcement(self):
        """显示波次公告"""
        if self.wave_preparation and self.wave_prep_timer > 30:
            alpha = min(255, (self.wave_prep_timer - 30) * 8)
            if self.current_wave == self.total_waves:
                text = f"FINAL WAVE {self.current_wave}!"
                color = RED
            elif self.current_wave >= 13:
                text = f"Wave {self.current_wave} - BOSS WAVE!"
                color = ORANGE
            else:
                text = f"Wave {self.current_wave}"
                color = YELLOW
            
            wave_text = self.draw_text(text, 48, color)
            text_rect = wave_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
            wave_surf = pygame.Surface((text_rect.width + 40, text_rect.height + 20), pygame.SRCALPHA)
            wave_surf.fill((0, 0, 0, 150))
            MainGame.window.blit(wave_surf, (text_rect.x - 20, text_rect.y - 10))
            MainGame.window.blit(wave_text, text_rect)
            
            info_text = f"Enemies: {self.enemies_to_spawn_in_wave}"
            info_display = self.draw_text(info_text, 24, WHITE)
            info_rect = info_display.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 10))
            MainGame.window.blit(info_display, info_rect)

    def spawn_wave_enemy(self):
        """生成波次敌人"""
        if not self.wave_active or self.wave_preparation:
            return
        
        if self.enemies_spawned_in_wave >= self.enemies_to_spawn_in_wave:
            return
        
        if self.current_config_index >= len(self.wave_data.enemy_configs):
            return
        
        current_config = self.wave_data.enemy_configs[self.current_config_index]
        
        self.config_spawn_timer += 1
        if self.config_spawn_timer >= current_config['interval']:
            self.config_spawn_timer = 0
            
            self._create_enemy(current_config['level'])
            self.current_config_spawned += 1
            self.enemies_spawned_in_wave += 1
            
            if self.current_config_spawned >= current_config['count']:
                self.current_config_index += 1
                self.current_config_spawned = 0
                self.config_spawn_timer = 0
    
    def _create_enemy(self, level):
        """创建敌人（强制使用1级）"""
        if self.cur_level == 1:
            base_path = ROAD1_CENTER
            off = random.choice([OFFSET_TOP, OFFSET_MID, OFFSET_BOT])
            path = [(x, y + off) for x, y in base_path]
        else:
            base_path = random.choice([ROAD2_UP_CENTER, ROAD2_DOWN_CENTER])
            off = random.choice([OFFSET_TOP, OFFSET_MID, OFFSET_BOT])
            path = [(x, y + off) for x, y in base_path]
        
        # 创建1级敌人
        enemy = Enemy(1)
        enemy.path = path
        enemy.x, enemy.y = enemy.path[0]
        self.enemies.append(enemy)

    def draw_text(self, content, size, color):
        """绘制文本"""
        font = pygame.font.Font(None, size)
        return font.render(content, True, color)

    def init_tower_spots(self):
        """初始化塔位（根据关卡）"""
        self.tower_spots.clear()
        if self.cur_level == 1:
            # 关卡1：6个塔位（上下两排）
            self.tower_spots = [(250, 190), (450, 190), (650, 190),
                                (250, 390), (450, 390), (650, 390)]
        else:
            # 关卡2：4个塔位
            self.tower_spots = [(250, 90), (400, 200),
                                (250, 510), (400, 360)]

    def init_spawn_buttons(self):
        """初始化出怪按钮"""
        self.spawn_buttons.clear()
        if self.cur_level == 1:
            # 关卡1：1个出怪口
            self.spawn_buttons.append(SpawnButton(60, 290))
        else:
            # 关卡2：2个出怪口
            self.spawn_buttons.append(SpawnButton(60, 160))
            self.spawn_buttons.append(SpawnButton(60, 420))

    def draw_tower_spots(self):
        """绘制塔位"""
        spot_texture = image_manager.get_image('tower_spot')
        for (x, y) in self.tower_spots:
            has_tower = any(t.x == x and t.y == y for t in self.towers)
            if not has_tower:
                if spot_texture:
                    img_rect = spot_texture.get_rect(center=(x, y))
                    MainGame.window.blit(spot_texture, img_rect)
                else:
                    pygame.draw.circle(MainGame.window, GRAY, (x, y), TOWER_SPOT_RADIUS, 2)

    def draw_spawn_buttons(self):
        """绘制所有出怪按钮"""
        for btn in self.spawn_buttons:
            btn.update(self.current_wave, self.wave_ready)
            btn.draw(MainGame.window)

    def check_spawn_button_click(self, mx, my):
        """检查是否点击了出怪按钮"""
        for btn in self.spawn_buttons:
            if btn.is_clicked(mx, my):
                self.trigger_wave()
                return True
        return False

    def draw_build_panel(self):
        """绘制建造面板"""
        spot_x, spot_y = BUILD_SPOT
        icon_size = 64
        gap = 12
        price_height = 20
        panel_w = icon_size * 4 + gap * 5
        panel_h = icon_size + gap * 2 + price_height
        px = spot_x - panel_w // 2
        py = spot_y - panel_h // 2
        panel_bg = pygame.Surface((panel_w, panel_h))
        panel_bg.set_alpha(220)
        panel_bg.fill((40, 40, 40))
        MainGame.window.blit(panel_bg, (px, py))
        pygame.draw.rect(MainGame.window, YELLOW, (px, py, panel_w, panel_h), 3)
        
        # 四种塔的图标和价格
        icons = ['build_arrow', 'build_mage', 'build_cannon', 'build_barracks']
        costs = [50, 80, 100, 120]
        for i, icon_name in enumerate(icons):
            icon = image_manager.get_image(icon_name, (icon_size, icon_size))
            ix = px + gap + i * (icon_size + gap)
            iy = py + gap
            if icon:
                MainGame.window.blit(icon, (ix, iy))
            else:
                pygame.draw.rect(MainGame.window, GRAY, (ix, iy, icon_size, icon_size))
                pygame.draw.rect(MainGame.window, YELLOW, (ix, iy, icon_size, icon_size), 2)
            price_text = self.draw_text(f"${costs[i]}", 18, YELLOW)
            text_rect = price_text.get_rect(center=(ix + icon_size // 2, iy + icon_size + price_height // 2))
            MainGame.window.blit(price_text, text_rect)
            
            # 鼠标悬停效果
            mouse_x, mouse_y = pygame.mouse.get_pos()
            if ix <= mouse_x <= ix + icon_size and iy <= mouse_y <= iy + icon_size:
                pygame.draw.rect(MainGame.window, YELLOW, (ix-2, iy-2, icon_size+4, icon_size+4), 2)

    def draw_sell_panel(self):
        """绘制出售面板"""
        tx, ty = SELL_TOWER.x, SELL_TOWER.y
        panel_w = 220
        panel_h = 90
        px = tx - panel_w // 2
        py = ty - panel_h - 20
        panel_bg = pygame.Surface((panel_w, panel_h))
        panel_bg.set_alpha(220)
        panel_bg.fill((40, 40, 40))
        MainGame.window.blit(panel_bg, (px, py))
        pygame.draw.rect(MainGame.window, YELLOW, (px, py, panel_w, panel_h), 3)
        pygame.draw.rect(MainGame.window, (200, 200, 200), (px+3, py+3, panel_w-6, panel_h-6), 1)
        
        # 出售按钮
        price = int(SELL_TOWER.cost * 0.7)
        sell_btn_rect = pygame.Rect(px + 10, py + 10, panel_w - 20, 30)
        pygame.draw.rect(MainGame.window, (60, 60, 60), sell_btn_rect, border_radius=5)
        pygame.draw.rect(MainGame.window, RED, sell_btn_rect, 2, border_radius=5)
        sell_text = self.draw_text(f"Sell for ${price}", 22, RED)
        text_rect = sell_text.get_rect(center=sell_btn_rect.center)
        MainGame.window.blit(sell_text, text_rect)
        
        # 兵营部署按钮
        if isinstance(SELL_TOWER, BarracksTower):
            deploy_btn_rect = pygame.Rect(px + 10, py + 48, panel_w - 20, 30)
            pygame.draw.rect(MainGame.window, (60, 60, 60), deploy_btn_rect, border_radius=5)
            pygame.draw.rect(MainGame.window, CYAN, deploy_btn_rect, 2, border_radius=5)
            deploy_text = self.draw_text("Deploy Soldiers", 20, CYAN)
            deploy_rect = deploy_text.get_rect(center=deploy_btn_rect.center)
            MainGame.window.blit(deploy_text, deploy_rect)

    def draw_deploy_panel(self):
        """绘制部署面板"""
        tx, ty = DEPLOY_BARRACKS.x, DEPLOY_BARRACKS.y
        panel_w = 300
        panel_h = 70
        px = tx - panel_w // 2
        py = ty - panel_h - 20
        panel_bg = pygame.Surface((panel_w, panel_h))
        panel_bg.set_alpha(220)
        panel_bg.fill((40, 40, 40))
        MainGame.window.blit(panel_bg, (px, py))
        pygame.draw.rect(MainGame.window, YELLOW, (px, py, panel_w, panel_h), 3)
        pygame.draw.rect(MainGame.window, (200, 200, 200), (px+3, py+3, panel_w-6, panel_h-6), 1)
        
        hint = self.draw_text("Click on road to deploy", 20, YELLOW)
        cancel = self.draw_text("ESC or Right-click to cancel", 18, RED)
        hint_rect = hint.get_rect(center=(px + panel_w//2, py + 20))
        cancel_rect = cancel.get_rect(center=(px + panel_w//2, py + 48))
        MainGame.window.blit(hint, hint_rect)
        MainGame.window.blit(cancel, cancel_rect)

    # ===========================================================
    # 界面绘制方法 - 菜单、选关、地图
    # ===========================================================
    
    # 绘制主菜单界面，包含背景图片、标题和开始按钮
    def draw_menu(self):
        # 从图片管理器中获取主菜单背景图片
        menu_bg = image_manager.get_image('menu_bg')
        # 如果背景图片存在就绘制，否则用黑色填充作为后备
        if menu_bg:
            MainGame.window.blit(menu_bg, (0, 0))
        else:
            MainGame.window.fill(BLACK)
        # 创建游戏标题文字，黄色，字号60
        title = self.draw_text("KINGDOM DEFENSE", 60, YELLOW)
        # 创建开始按钮文字，绿色，字号50
        btn_start = self.draw_text("START GAME", 50, GREEN)
        # 创建开始按钮的矩形区域，位于(300,300)，宽度300，高度60
        btn_rect = pygame.Rect(300, 300, 300, 60)
        # 绘制按钮背景，深灰色，圆角半径为10
        pygame.draw.rect(MainGame.window, (50, 50, 50), btn_rect, border_radius=10)
        # 绘制按钮边框，黄色，线宽3，圆角半径为10
        pygame.draw.rect(MainGame.window, YELLOW, btn_rect, 3, border_radius=10)
        # 将标题文字绘制到窗口的(250, 180)位置
        MainGame.window.blit(title, (250, 180))
        # 将开始按钮文字绘制到窗口的(330, 320)位置
        MainGame.window.blit(btn_start, (330, 320))

    # 绘制选关界面，包含背景图片、标题和关卡选择按钮
    def draw_select(self):
        # 从图片管理器中获取选关界面背景图片
        select_bg = image_manager.get_image('select_bg')
        # 如果背景图片存在就绘制，否则用黑色填充作为后备
        if select_bg:
            MainGame.window.blit(select_bg, (0, 0))
        else:
            MainGame.window.fill(BLACK)
        # 创建选关标题文字，黄色，字号60
        title = self.draw_text("SELECT LEVEL", 60, YELLOW)
        # 创建关卡1文字，绿色，字号40
        lvl1 = self.draw_text("LEVEL 1 - SINGLE ROAD", 40, GREEN)
        # 创建关卡2文字，红色，字号40
        lvl2 = self.draw_text("LEVEL 2 - TWO ROAD MERGE", 40, RED)
        # 创建关卡1按钮矩形区域，位于(200,280)，宽度500，高度50
        btn1_rect = pygame.Rect(200, 280, 500, 50)
        # 创建关卡2按钮矩形区域，位于(200,370)，宽度500，高度50
        btn2_rect = pygame.Rect(200, 370, 500, 50)
        # 绘制关卡1按钮背景，深灰色，圆角半径为10
        pygame.draw.rect(MainGame.window, (40, 40, 40), btn1_rect, border_radius=10)
        # 绘制关卡2按钮背景，深灰色，圆角半径为10
        pygame.draw.rect(MainGame.window, (40, 40, 40), btn2_rect, border_radius=10)
        # 绘制关卡1按钮边框，绿色，线宽2，圆角半径为10
        pygame.draw.rect(MainGame.window, GREEN, btn1_rect, 2, border_radius=10)
        # 绘制关卡2按钮边框，红色，线宽2，圆角半径为10
        pygame.draw.rect(MainGame.window, RED, btn2_rect, 2, border_radius=10)
        # 将标题文字绘制到窗口的(270, 120)位置
        MainGame.window.blit(title, (270, 120))
        # 将关卡1文字绘制到窗口的(280, 290)位置
        MainGame.window.blit(lvl1, (280, 290))
        # 将关卡2文字绘制到窗口的(220, 380)位置
        MainGame.window.blit(lvl2, (220, 380))

    # ===========================================================
    # 地图和UI绘制方法
    # ===========================================================
    
    # 绘制地图背景
    def draw_map(self):
        """绘制地图背景"""
        if self.cached_background is None:
            # 尝试加载背景图片
            bg_paths = ["images/background.png", "images/background.jpg", "images/bg.png"]
            for path in bg_paths:
                if os.path.exists(path):
                    try:
                        bg_image = pygame.image.load(path).convert()
                        bg_image = pygame.transform.scale(bg_image, (SCREEN_WIDTH, SCREEN_HEIGHT))
                        self.cached_background = bg_image
                        break
                    except:
                        continue
            # 如果没有背景图片，创建网格背景
            if self.cached_background is None:
                self.cached_background = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                self.cached_background.fill((20, 40, 20))
                for y in range(0, SCREEN_HEIGHT, 20):
                    for x in range(0, SCREEN_WIDTH, 20):
                        if (x + y) % 40 == 0:
                            pygame.draw.circle(self.cached_background, (30, 60, 30), (x, y), 2)
        MainGame.window.blit(self.cached_background, (0, 0))

    def draw_ui(self):
        """绘制UI界面（金币、生命、波次信息）"""
        ui_bg = pygame.Surface((SCREEN_WIDTH, 60))
        ui_bg.set_alpha(180)
        ui_bg.fill((20, 20, 30))
        MainGame.window.blit(ui_bg, (0, 0))
        
        # 显示信息
        lvl = self.draw_text(f"LEVEL: {self.cur_level}", 32, WHITE)
        gold = self.draw_text(f"GOLD: {self.gold}", 32, YELLOW)
        hp = self.draw_text(f"HP: {self.hp}", 32, RED)
        
        wave_text = f"WAVE: {self.current_wave}/{self.total_waves}"
        wave_color = YELLOW if self.wave_ready else CYAN if self.wave_active else WHITE
        wave_display = self.draw_text(wave_text, 32, wave_color)
        
        MainGame.window.blit(lvl, (20, 15))
        MainGame.window.blit(wave_display, (180, 15))
        MainGame.window.blit(gold, (400, 15))
        MainGame.window.blit(hp, (620, 15))
        
        # 显示波次状态提示
        if self.wave_ready and not self.wave_active:
            status_text = self.draw_text("Click spawn button to send wave!", 18, YELLOW)
            text_rect = status_text.get_rect(center=(SCREEN_WIDTH // 2, 45))
            MainGame.window.blit(status_text, text_rect)
        elif self.wave_active and not self.wave_preparation:
            remaining = self.enemies_to_spawn_in_wave - self.enemies_spawned_in_wave
            alive = len([e for e in self.enemies if e.live])
            total_remaining = remaining + alive
            if total_remaining > 0:
                remain_text = self.draw_text(f"Remaining: {total_remaining}", 20, WHITE)
                MainGame.window.blit(remain_text, (SCREEN_WIDTH // 2 - 50, 45))
        
        # 游戏结束画面
        if self.game_over:
            game_over_bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            game_over_bg.set_alpha(128)
            game_over_bg.fill((0, 0, 0))
            MainGame.window.blit(game_over_bg, (0, 0))
            game_over_text = self.draw_text("GAME OVER", 72, RED)
            restart_text = self.draw_text("Press R to restart", 36, WHITE)
            MainGame.window.blit(game_over_text, (300, 250))
            MainGame.window.blit(restart_text, (340, 350))
        
        # 胜利画面
        if self.win:
            win_bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            win_bg.set_alpha(128)
            win_bg.fill((0, 0, 0))
            MainGame.window.blit(win_bg, (0, 0))
            win_text = self.draw_text("YOU WIN!", 72, GREEN)
            next_text = self.draw_text("Press N for next level", 36, WHITE)
            MainGame.window.blit(win_text, (330, 250))
            MainGame.window.blit(next_text, (310, 350))

    def check_click_spot(self, mx, my):
        """检查是否点击了塔位"""
        for (x, y) in self.tower_spots:
            if ((mx - x)**2 + (my - y)**2)**0.5 < TOWER_SPOT_RADIUS:
                if not any(t.x == x and t.y == y for t in self.towers):
                    return (x, y)
        return None

    def check_click_tower(self, mx, my):
        """检查是否点击了塔"""
        for t in self.towers:
            if ((mx - t.x)**2 + (my - t.y)**2)**0.5 < 20:
                return t
        return None

    def get_build_icon_clicked(self, mx, my):
        """获取建造面板中点击的图标"""
        spot_x, spot_y = BUILD_SPOT
        icon_size = 64
        gap = 12
        price_height = 20
        panel_w = icon_size * 4 + gap * 5
        panel_h = icon_size + gap * 2 + price_height
        px = spot_x - panel_w // 2
        py = spot_y - panel_h // 2
        for i in range(4):
            ix = px + gap + i * (icon_size + gap)
            iy = py + gap
            if ix <= mx <= ix + icon_size and iy <= my <= iy + icon_size:
                return i + 1
        return 0

    def build_tower(self, spot, idx):
        """建造塔"""
        global GAME_STATE, BUILD_SPOT
        x, y = spot
        if idx == 1 and self.gold >= 50:
            self.towers.append(ArrowTower(x, y))
            self.gold -= 50
        elif idx == 2 and self.gold >= 80:
            self.towers.append(MageTower(x, y))
            self.gold -= 80
        elif idx == 3 and self.gold >= 100:
            self.towers.append(CannonTower(x, y))
            self.gold -= 100
        elif idx == 4 and self.gold >= 120:
            barracks = BarracksTower(x, y)
            self.towers.append(barracks)
            self.gold -= 120
            barracks.initial_spawn()
        BUILD_SPOT = None
        GAME_STATE = "game"

    def sell_tower(self):
        """出售塔"""
        global GAME_STATE, SELL_TOWER
        self.gold += int(SELL_TOWER.cost * 0.7)
        self.towers.remove(SELL_TOWER)
        SELL_TOWER = None
        GAME_STATE = "game"

    def handle_click(self, pos, button=1):
        """处理鼠标点击事件"""
        global GAME_STATE, BUILD_SPOT, SELL_TOWER, DEPLOY_BARRACKS
        x, y = pos
        
        # 右键取消
        if button == 3:
            if GAME_STATE == "deploy":
                DEPLOY_BARRACKS = None
                GAME_STATE = "game"
            return
        
        # 状态机处理点击
        if GAME_STATE == "menu":
            if 300 < x < 600 and 300 < y < 360:
                GAME_STATE = "select"
                
        elif GAME_STATE == "select":
            if 200 < x < 700 and 280 < y < 330:
                self.reset_game()
                self.cur_level = 1
                self.init_tower_spots()
                self.init_spawn_buttons()
                GAME_STATE = "game"
            if 200 < x < 700 and 370 < y < 420:
                self.reset_game()
                self.cur_level = 2
                self.init_tower_spots()
                self.init_spawn_buttons()
                GAME_STATE = "game"
                
        elif GAME_STATE == "game" and not self.game_over and not self.win:
            # 检查出怪按钮
            if self.check_spawn_button_click(x, y):
                return
            spot = self.check_click_spot(x, y)
            tower = self.check_click_tower(x, y)
            if spot:
                BUILD_SPOT = spot
                GAME_STATE = "build"
            elif tower:
                SELL_TOWER = tower
                GAME_STATE = "sell"
                
        elif GAME_STATE == "build":
            icon_index = self.get_build_icon_clicked(x, y)
            if icon_index > 0:
                self.build_tower(BUILD_SPOT, icon_index)
            else:
                BUILD_SPOT = None
                GAME_STATE = "game"
                
        elif GAME_STATE == "sell":
            tx, ty = SELL_TOWER.x, SELL_TOWER.y
            panel_w = 220
            panel_h = 90
            px = tx - panel_w // 2
            py = ty - panel_h - 20
            sell_btn_rect = pygame.Rect(px + 10, py + 10, panel_w - 20, 30)
            if sell_btn_rect.collidepoint(x, y):
                self.sell_tower()
                return
            if isinstance(SELL_TOWER, BarracksTower):
                deploy_btn_rect = pygame.Rect(px + 10, py + 48, panel_w - 20, 30)
                if deploy_btn_rect.collidepoint(x, y):
                    DEPLOY_BARRACKS = SELL_TOWER
                    GAME_STATE = "deploy"
                    DEPLOY_BARRACKS.start_deploy()
                    return
            SELL_TOWER = None
            GAME_STATE = "game"
            
        elif GAME_STATE == "deploy":
            if DEPLOY_BARRACKS:
                DEPLOY_BARRACKS.deploy_soldiers(x, y)
            DEPLOY_BARRACKS = None
            GAME_STATE = "game"

    def run(self):
        """游戏主循环"""
        global GAME_STATE
        while True:
            self.clock.tick(FPS)
            
            # 事件处理
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self.handle_click(event.pos, event.button)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        global BUILD_SPOT, SELL_TOWER, DEPLOY_BARRACKS
                        BUILD_SPOT = None
                        SELL_TOWER = None
                        DEPLOY_BARRACKS = None
                        GAME_STATE = "game"
                    if event.key == pygame.K_r and self.game_over:
                        self.reset_game()
                        self.init_tower_spots()
                        self.init_spawn_buttons()
                        self.game_over = False
                        GAME_STATE = "game"
                    if event.key == pygame.K_n and self.win:
                        self.cur_level += 1
                        if self.cur_level > 2:
                            self.cur_level = 1
                        self.reset_game()
                        self.init_tower_spots()
                        self.init_spawn_buttons()
                        self.win = False
                        GAME_STATE = "game"
                    if event.key == pygame.K_SPACE and GAME_STATE == "game" and not self.game_over and not self.win:
                        self.trigger_wave()

            # 更新鼠标悬停状态
            mouse_x, mouse_y = pygame.mouse.get_pos()
            for btn in self.spawn_buttons:
                btn.check_hover(mouse_x, mouse_y)

            # 绘制
            if GAME_STATE in ["menu", "select"]:
                if GAME_STATE == "menu":
                    self.draw_menu()
                else:
                    self.draw_select()
            else:
                self.draw_map()
                self.draw_tower_spots()
                self.draw_spawn_buttons()
                self.draw_ui()

                for e in self.enemies:
                    if e.live:
                        e.draw(MainGame.window)

                for t in self.towers:
                    t.draw(MainGame.window)

                if GAME_STATE == "game":
                    if not self.game_over and not self.win:
                        self.update_wave_system()
                        self.update_enemies()
                        self.update_towers()
                    if self.wave_preparation:
                        self.show_wave_announcement()
                elif GAME_STATE == "build":
                    self.draw_build_panel()
                elif GAME_STATE == "sell":
                    self.draw_sell_panel()
                elif GAME_STATE == "deploy":
                    self.draw_deploy_panel()
                    pygame.draw.circle(MainGame.window, YELLOW, (mouse_x, mouse_y), 15, 2)
                    pygame.draw.circle(MainGame.window, YELLOW, (mouse_x, mouse_y), 8, 1)

            pygame.display.update()

    def update_wave_system(self):
        """更新波次系统"""
        # 准备阶段
        if self.wave_preparation:
            self.wave_prep_timer -= 1
            if self.wave_prep_timer <= 0:
                self.wave_preparation = False
        # 波次进行中
        elif self.wave_active:
            self.spawn_wave_enemy()
            
            # 检查波次是否完成
            if self.enemies_spawned_in_wave >= self.enemies_to_spawn_in_wave:
                if len(self.enemies) == 0:
                    self.wave_complete_timer += 1
                    if self.wave_complete_timer >= 60:
                        self.wave_active = False
                        self.wave_complete_timer = 0
                        
                        # 波次奖励
                        wave_bonus = 50 + self.current_wave * 5
                        self.gold += wave_bonus
                        
                        # 检查游戏胜利
                        if self.current_wave >= self.total_waves:
                            self.win = True
                        else:
                            self.current_wave += 1
                            self.wave_ready = True
                else:
                    self.wave_complete_timer = 0

    def update_enemies(self):
        """更新所有敌人"""
        for e in self.enemies[:]:
            if e.hp <= 0:
                e.live = False
            if e.live:
                if e.move():
                    self.hp -= 1  # 到达终点扣血
                    e.live = False
            else:
                if e in self.enemies:
                    self.enemies.remove(e)
                    self.gold += e.reward  # 击杀奖励
        if self.hp <= 0:
            self.game_over = True

    def update_towers(self):
        """更新所有塔"""
        for t in self.towers:
            if not isinstance(t, BarracksTower):
                t.attack(self.enemies)
            if isinstance(t, BarracksTower):
                t.update_soldiers(self.enemies)
                for e in self.enemies:
                    if e.live and e.blocked:
                        e.attack_soldiers(t.soldiers)


# ===========================================================
# 启动游戏
# ===========================================================
if __name__ == "__main__":
    game = MainGame()
    game.run()