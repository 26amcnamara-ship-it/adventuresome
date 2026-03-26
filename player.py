from settings import *
import os


class Player(pygame.sprite.Sprite):
    def __init__(self, pos, groups, collison_sprites):
        super().__init__(groups)
        base_dir = os.path.dirname(__file__)
        file_path = os.path.join(base_dir, 'images/player/down/0.png')
        self.image = pygame.image.load(file_path).convert_alpha()
        self.rect = self.image.get_rect(center = pos)
        self.hitbox_rect = self.rect.inflate(-60, 0)

        #movement
        self.direction = pygame.math.Vector2(1,0)
        self.speed = 500 

        self.pos = pygame.math.Vector2(self.rect.center)
        self.direction = pygame.math.Vector2()
        self.collision_sprites = collison_sprites

    
    def input(self):
        keys = pygame.key.get_pressed()
        # Calculate direction
        self.direction.x = int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT])
        self.direction.y = int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP])
        
        # Normalize so diagonal movement isn't faster
        if self.direction.magnitude() > 0:
            self.direction = self.direction.normalize()
        
        # REMOVE the line that sets self.rect.center here! 
        # Moving should only happen in the move() method.

    def move(self, dt):
        # 1. Update Horizontal Position
        self.pos.x += self.direction.x * self.speed * dt
        self.hitbox_rect.centerx = round(self.pos.x) # Move the hitbox
        self.collision('horizontal')                 # Check for walls
        self.rect.centerx = self.hitbox_rect.centerx  # Make the sprite follow hitbox

        # 2. Update Vertical Position
        self.pos.y += self.direction.y * self.speed * dt
        self.hitbox_rect.centery = round(self.pos.y) # Move the hitbox
        self.collision('vertical')                   # Check for walls
        self.rect.centery = self.hitbox_rect.centery  # Make the sprite follow hitbox

    def collision(self, direction):
        for sprite in self.collision_sprites:
            if sprite.rect.colliderect(self.hitbox_rect):
                if direction == 'horizontal':
                    if self.direction.x > 0: #moving right
                        self.hitbox_rect.right = sprite.rect.left
                    if self.direction.x < 0: #moving left
                        self.hitbox_rect.left = sprite.rect.right
                if direction == 'vertical':
                    if self.direction.y > 0: #moving down
                        self.hitbox_rect.bottom = sprite.rect.top
                    if self.direction.y < 0: #moving up
                        self.hitbox_rect.top = sprite.rect.bottom

    def update(self, dt):
        self.input()
        self.move(dt)
