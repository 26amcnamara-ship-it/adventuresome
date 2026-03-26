from settings import *
import os
import pygame
from random import randint


class Enemy(pygame.sprite.Sprite):
    def __init__(self, pos, groups, player, collision_sprites):
        super().__init__(groups)
        # Try to load an enemy image from images/0.png
        img_path = os.path.join(os.path.dirname(__file__), 'images', '0.png')
        if os.path.exists(img_path):
            try:
                self.image = pygame.image.load(img_path).convert_alpha()
            except Exception:
                self.image = pygame.Surface((50, 50), pygame.SRCALPHA)
                self.image.fill((255, 0, 0))
        else:
            # Fallback placeholder
            self.image = pygame.Surface((50, 50), pygame.SRCALPHA)
            self.image.fill((255, 0, 0))
        self.rect = self.image.get_rect(center=pos)
        # Slightly tighter hitbox than the sprite
        self.hitbox_rect = self.rect.inflate(-10, -10)
        
        self.player = player
        self.collision_sprites = collision_sprites
        self.speed = 150
        self.pos = pygame.math.Vector2(self.rect.center)
        
        # Health
        self.health = 1
        self.damage = 10
        
        # Collision cooldown
        self.collision_cooldown = 0
        
    def update(self, dt):
        # Decrease collision cooldown
        if self.collision_cooldown > 0:
            self.collision_cooldown -= dt
        
        # Chase the player
        direction = self.player.pos - self.pos
        if direction.magnitude() > 0:
            direction = direction.normalize()
        
        self.pos += direction * self.speed * dt
        self.hitbox_rect.center = self.pos
        self.rect.center = self.hitbox_rect.center
        
    def check_collision_with_player(self):
        """Check if enemy collided with player (with cooldown)"""
        if self.hitbox_rect.colliderect(self.player.hitbox_rect):
            if self.collision_cooldown <= 0:
                self.collision_cooldown = 1.0  # 1 second cooldown between hits
                return True
        return False
    
    def take_damage(self, amount):
        """Enemy takes damage"""
        self.health -= amount
        if self.health <= 0:
            self.kill()
            return True
        return False
