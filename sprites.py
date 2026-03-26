import os
import math
import pygame
from settings import *


class Sprite(pygame.sprite.Sprite):
    def __init__(self, pos, surf, groups):
        super().__init__(groups)
        self.image = surf
        self.rect = self.image.get_rect(center=pos)


class CollisionSprite(pygame.sprite.Sprite):
    def __init__(self, pos, surf, groups):
        super().__init__(groups)
        # surf may be: (w,h) tuple -> create surface, a filename -> load image, or a Surface
        if isinstance(surf, tuple):
            self.image = pygame.Surface(surf, pygame.SRCALPHA)
            self.image.fill((0, 0, 255))
        elif isinstance(surf, str):
            # treat as image filename relative to the module images/ folder
            img_path = os.path.join(os.path.dirname(__file__), 'images', surf)
            if os.path.exists(img_path):
                try:
                    self.image = pygame.image.load(img_path).convert_alpha()
                except Exception:
                    self.image = pygame.Surface((50, 50), pygame.SRCALPHA)
                    self.image.fill((0, 0, 255))
            else:
                self.image = pygame.Surface((50, 50), pygame.SRCALPHA)
                self.image.fill((0, 0, 255))
        elif isinstance(surf, pygame.Surface):
            self.image = surf
        else:
            self.image = pygame.Surface((50, 50), pygame.SRCALPHA)
            self.image.fill((0, 0, 255))

        self.rect = self.image.get_rect(center=pos)


class Gun(pygame.sprite.Sprite):
    def __init__(self, pos, player, groups):
        super().__init__(groups)
        self.player = player
        self.distance = 140

        self.player_direction = pygame.math.Vector2(1, 0)
        gun_path = os.path.join(os.path.dirname(__file__), 'images', 'gun.png')
        if os.path.exists(gun_path):
            self.gun_surf = pygame.image.load(gun_path).convert_alpha()
        else:
            self.gun_surf = pygame.Surface((20, 10), pygame.SRCALPHA)
            pygame.draw.rect(self.gun_surf, (255, 0, 0), self.gun_surf.get_rect())

        # Keep an original copy for clean rotations
        self.original_surf = self.gun_surf
        self.image = self.original_surf
        self.angle = 0.0

        if hasattr(self.player, 'rect'):
            self.rect = self.image.get_rect(center=self.player.rect.center + self.player_direction * self.distance)
        else:
            self.rect = self.image.get_rect(center=pos)

    def update(self, dt):
        # Allow keyboard rotation (left/right) or fall back to mouse aim
        keys = pygame.key.get_pressed()
        use_keyboard = keys[pygame.K_LEFT] or keys[pygame.K_RIGHT] or keys[pygame.K_a] or keys[pygame.K_d]

        if use_keyboard:
            # rotate with left/right or A/D
            rot_speed = 180  # degrees per second
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                self.angle += rot_speed * dt
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                self.angle -= rot_speed * dt
            # convert angle to a direction vector
            rad = math.radians(self.angle)
            direction = pygame.math.Vector2(math.cos(rad), math.sin(rad))
        else:
            # Mouse aim: point from player center to mouse
            mx, my = pygame.mouse.get_pos()
            px, py = self.player.rect.center
            dx, dy = mx - px, my - py
            direction = pygame.math.Vector2(dx, dy)
            if direction.length() != 0:
                direction = direction.normalize()
            # compute angle in degrees for sprite rotation (pygame rotates CCW)
            angle_deg = math.degrees(math.atan2(dy, dx))
            self.angle = angle_deg

        # Position the gun around the player
        offset = direction * self.distance
        center = (self.player.rect.centerx + offset.x, self.player.rect.centery + offset.y)

        # Rotate the original surface and update rect
        rotated = pygame.transform.rotate(self.original_surf, -self.angle)
        self.image = rotated
        self.rect = self.image.get_rect(center=center)


class Bullet(pygame.sprite.Sprite):
    def __init__(self, pos, direction, groups, speed=900, damage=1):
        super().__init__(groups)
        # Try to load bullet image, otherwise make a small circle
        bullet_path = os.path.join(os.path.dirname(__file__), 'images', 'bullet.png')
        if os.path.exists(bullet_path):
            try:
                self.image = pygame.image.load(bullet_path).convert_alpha()
            except Exception:
                self.image = pygame.Surface((8, 8), pygame.SRCALPHA)
                pygame.draw.circle(self.image, (255, 255, 0), (4, 4), 4)
        else:
            self.image = pygame.Surface((8, 8), pygame.SRCALPHA)
            pygame.draw.circle(self.image, (255, 255, 0), (4, 4), 4)

        self.rect = self.image.get_rect(center=pos)
        self.pos = pygame.math.Vector2(pos)
        # direction should be a Vector2
        if isinstance(direction, pygame.math.Vector2):
            dirv = direction
        else:
            dirv = pygame.math.Vector2(direction)
        if dirv.length() != 0:
            self.direction = dirv.normalize()
        else:
            self.direction = pygame.math.Vector2(1, 0)

        self.speed = speed
        self.velocity = self.direction * self.speed
        self.damage = damage

    def update(self, dt):
        # Move and kill when off-screen
        self.pos += self.velocity * dt
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if (self.rect.right < 0 or self.rect.left > WINDOW_WIDTH or
            self.rect.bottom < 0 or self.rect.top > WINDOW_HEIGHT):
            self.kill()

