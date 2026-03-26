import os
from settings import *
from player import Player
from enemy import Enemy
import pygame
import math
from sprites import *
import sys
from random import randint

# You'll need to initialize pygame before loading map data 
# that contains images


# Using load_pygame makes the data much easier to work with in your loop

class Game:
    def __init__(self):
        pygame.init()
        self.display_surface = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Adventure Game")
        self.clock = pygame.time.Clock()
        self.running = True

        # Groups
        self.all_sprites = pygame.sprite.Group()
        self.collision_sprites = pygame.sprite.Group()
        self.enemy_sprites = pygame.sprite.Group()
        self.bullet_sprites = pygame.sprite.Group()

        # Objects
        self.player = Player((400,300), self.all_sprites, self.collision_sprites)
        self.gun = Gun((0,0), self.player, self.all_sprites)
        for i in range(6):
            x, y = randint(0, WINDOW_WIDTH), randint(0, WINDOW_HEIGHT)
            # Use enemy image `images/0.png` for collision sprites instead of blue rectangles
            CollisionSprite((x, y), '0.png', (self.all_sprites, self.collision_sprites))

        # Enemies
        # Wave / spawn settings
        self.wave = 1
        self.enemies_per_wave = 3
        # Game state (initialize once here so spawn_enemies doesn't reset them)
        self.player_health = 100
        self.score = 0
        # Wave / spawn visual countdown
        self.wave_countdown_active = False
        self.wave_countdown = 0.0
        self.next_wave_size = 0
        self.message_font = pygame.font.Font(None, 48)
        # Font for HUD
        self.font = pygame.font.Font(None, 30)
        # 2-minute timer (seconds)
        self.time_left = 120.0
        self.game_over_flag = False
        self.paused = False

        self.spawn_enemies(self.enemies_per_wave)

    def spawn_enemies(self, count):
        """Spawn `count` enemies at random positions at least 150px from player."""
        for i in range(count):
            while True:
                x, y = randint(0, WINDOW_WIDTH), randint(0, WINDOW_HEIGHT)
                # use player's current position as center
                px, py = self.player.rect.center
                dist = ((x - px)**2 + (y - py)**2)**0.5
                if dist > 150:
                    break
            Enemy((x, y), (self.all_sprites, self.enemy_sprites), self.player, self.collision_sprites)



        # Setup Background
        bg_path = os.path.join(os.path.dirname(__file__), "background", "bg.png")
        if os.path.exists(bg_path):
            self.background = pygame.image.load(bg_path).convert()
            self.background = pygame.transform.scale(self.background, (WINDOW_WIDTH, WINDOW_HEIGHT))
        else:
            print(f"--- FILE NOT FOUND ---")
            print(f"Looked in: {bg_path}")
            self.background = None
        

    def run(self): # Aligned with __init__
        while self.running:
            dt = self.clock.tick() / 1000

            # 1. Event Loop
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                # Fire bullets on mouse click
                if event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = pygame.mouse.get_pos()
                    px, py = self.player.rect.center
                    direction = pygame.math.Vector2(mx - px, my - py)
                    if direction.length() != 0:
                        direction = direction.normalize()
                    spawn_pos = self.gun.rect.center
                    # Create bullet and add to sprite groups
                    Bullet(spawn_pos, direction, (self.all_sprites, self.bullet_sprites), speed=900, damage=1)
                # Pause on P key
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p:
                        self.paused = not self.paused

            # 2. Update
            if not self.paused:
                self.all_sprites.update(dt)

                # Update game timer
                if not self.game_over_flag:
                    self.time_left -= dt
                    if self.time_left <= 0:
                        self.time_left = 0
                        self.game_over_flag = True
                        # Show final game over screen (blocks until timeout or keypress)
                        restart = self.game_over_screen(title="Time Up - Game Over")
                        if restart:
                            self.reset()
                            continue
                        # Stop main loop after showing game over
                        self.running = False
                        break

                # Bullet -> Enemy collisions (explicit handling so we can debug/remove correctly)
                for bullet in list(self.bullet_sprites):
                    collided_enemies = pygame.sprite.spritecollide(bullet, self.enemy_sprites, False)
                    if collided_enemies:
                        for enemy in collided_enemies:
                            killed = enemy.take_damage(bullet.damage)
                            # Award points equal to damage dealt
                            self.score += bullet.damage
                            print(f"Bullet hit enemy at {enemy.rect.center}. damage={bullet.damage} remaining={getattr(enemy, 'health', 'N/A')} score={self.score}")
                            if killed:
                                print("Enemy killed")
                        # Remove the bullet after processing collisions
                        bullet.kill()
                        continue

                    # Also check static collision sprites (some 'ghost' visuals were created as CollisionSprite)
                    collided_statics = pygame.sprite.spritecollide(bullet, self.collision_sprites, False)
                    if collided_statics:
                        for sprite in collided_statics:
                            # If it's actually an Enemy (edge case), delegate to take_damage
                            if hasattr(sprite, 'take_damage'):
                                killed = sprite.take_damage(bullet.damage)
                                # Award points for damage to destructible static
                                self.score += bullet.damage
                                print(f"Bullet hit destructible at {sprite.rect.center}. remaining={getattr(sprite, 'health', 'N/A')} score={self.score}")
                                if killed:
                                    print("Destructible killed")
                            else:
                                # Otherwise assume it's a visual ghost we can remove
                                print(f"Bullet destroyed static sprite at {sprite.rect.center}")
                                sprite.kill()
                        bullet.kill()

                # Check enemy collisions with player
                for enemy in self.enemy_sprites:
                    if enemy.check_collision_with_player():
                        self.player_health -= enemy.damage
                        print(f"Player hit! Health: {self.player_health}")
                        if self.player_health <= 0:
                            # Trigger game over screen with death message
                            self.player_health = 0
                            self.game_over_flag = True
                            restart = self.game_over_screen(title="You Died")
                            if restart:
                                self.reset()
                                break
                            self.running = False
                            break

                # If all enemies are cleared, start a short countdown before next wave
                if len(self.enemy_sprites) == 0 and not self.wave_countdown_active:
                    # schedule next wave
                    self.next_wave_size = self.enemies_per_wave + 1
                    self.wave_countdown = 2.5  # seconds until next wave
                    self.wave_countdown_active = True
                    print(f"Next wave ({self.wave + 1}) in {self.wave_countdown} seconds")

                # Update countdown and spawn when it reaches zero
                if self.wave_countdown_active:
                    self.wave_countdown -= dt
                    if self.wave_countdown <= 0:
                        self.wave += 1
                        self.enemies_per_wave = self.next_wave_size
                        print(f"Spawning wave {self.wave} with {self.enemies_per_wave} enemies")
                        self.spawn_enemies(self.enemies_per_wave)
                        self.wave_countdown_active = False

            # 3. Draw
            if self.background:
                self.display_surface.blit(self.background, (0,0))
            else:
                self.display_surface.fill('black')

            self.all_sprites.draw(self.display_surface)
            # Draw player health in the top-left corner
            health_text = f"Health: {max(0, int(self.player_health))}"
            health_surf = self.font.render(health_text, True, (255, 255, 255))
            # Background for readability
            bg_rect = health_surf.get_rect(topleft=(10, 10)).inflate(8, 8)
            pygame.draw.rect(self.display_surface, (0, 0, 0), bg_rect)
            self.display_surface.blit(health_surf, (14, 14))
            # Draw timer in top-center (MM:SS)
            minutes = int(self.time_left) // 60
            seconds = int(self.time_left) % 60
            timer_text = f"Time: {minutes:02d}:{seconds:02d}"
            timer_surf = self.font.render(timer_text, True, (255, 255, 255))
            timer_rect = timer_surf.get_rect(midtop=(WINDOW_WIDTH // 2, 10)).inflate(8, 8)
            pygame.draw.rect(self.display_surface, (0, 0, 0), timer_rect)
            self.display_surface.blit(timer_surf, (WINDOW_WIDTH // 2 - timer_surf.get_width() // 2, 14))
            # Draw score in the top-right corner
            score_text = f"Score: {int(self.score)}"
            score_surf = self.font.render(score_text, True, (255, 255, 255))
            score_rect = score_surf.get_rect(topright=(WINDOW_WIDTH - 10, 10)).inflate(8, 8)
            pygame.draw.rect(self.display_surface, (0, 0, 0), score_rect)
            # inner blit offset a little from edge
            self.display_surface.blit(score_surf, (WINDOW_WIDTH - score_surf.get_width() - 14, 14))
            # Wave countdown message
            if self.wave_countdown_active:
                msg = f"Wave {self.wave + 1} in {max(0, self.wave_countdown):.1f}s"
                msg_surf = self.message_font.render(msg, True, (255, 255, 255))
                msg_rect = msg_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 4))
                bg = msg_surf.get_rect(center=msg_rect.center).inflate(16, 12)
                pygame.draw.rect(self.display_surface, (0, 0, 0), bg)
                self.display_surface.blit(msg_surf, msg_rect)
            # Pause message
            if self.paused:
                msg = "PAUSED"
                msg_surf = self.message_font.render(msg, True, (255, 255, 255))
                msg_rect = msg_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
                bg = msg_surf.get_rect(center=msg_rect.center).inflate(16, 12)
                pygame.draw.rect(self.display_surface, (0, 0, 0), bg)
                self.display_surface.blit(msg_surf, msg_rect)
            pygame.display.update()

        pygame.quit()
        sys.exit()

    def game_over_screen(self, timeout_ms=None, title=None):
        """Display final Game Over screen with score and health.
        Waits until key/mouse press. If `timeout_ms` (milliseconds) is provided,
        the screen will auto-exit after that timeout; otherwise it waits
        indefinitely until player input. `title` can be supplied to show a
        custom heading (e.g. 'You Died').
        """
        end_time = None
        if timeout_ms is not None:
            end_time = pygame.time.get_ticks() + timeout_ms
        pulse_period = 800

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    # If player presses 'R' or 'r' restart the game
                    if event.key == pygame.K_r:
                        return True
                    return False
                if event.type == pygame.MOUSEBUTTONDOWN:
                    # mouse click -> exit (not restart)
                    return False

            # Draw translucent overlay
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            if self.background:
                self.display_surface.blit(self.background, (0, 0))
                self.display_surface.blit(overlay, (0, 0))
            else:
                self.display_surface.fill((10, 10, 10))
                self.display_surface.blit(overlay, (0, 0))

            # Pulsing title
            heading = title if title is not None else "Game Over"
            t = pygame.time.get_ticks()
            pulse = 1.0 + 0.06 * math.sin(2 * math.pi * (t % pulse_period) / pulse_period)
            title_surf = self.message_font.render(heading, True, (255, 220, 50))
            # shadow
            shadow_surf = self.message_font.render(heading, True, (10, 10, 10))
            # apply scale
            title_scaled = pygame.transform.rotozoom(title_surf, 0, pulse)
            shadow_scaled = pygame.transform.rotozoom(shadow_surf, 0, pulse)

            title_rect = title_scaled.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 3))
            shadow_rect = shadow_scaled.get_rect(center=(title_rect.centerx + 6, title_rect.centery + 6))
            # draw shadow then title
            self.display_surface.blit(shadow_scaled, shadow_rect)
            self.display_surface.blit(title_scaled, title_rect)

            # Draw score and health inside a rounded rect
            info_w, info_h = 360, 120
            info_rect = pygame.Rect(0, 0, info_w, info_h)
            info_rect.center = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 20)
            pygame.draw.rect(self.display_surface, (20, 20, 20), info_rect, border_radius=12)
            pygame.draw.rect(self.display_surface, (120, 120, 120), info_rect, width=2, border_radius=12)

            score_s = self.font.render(f"Score: {int(self.score)}", True, (230, 230, 230))
            score_r = score_s.get_rect(midleft=(info_rect.left + 20, info_rect.centery - 12))
            self.display_surface.blit(score_s, score_r)

            health_s = self.font.render(f"Health: {max(0, int(self.player_health))}", True, (230, 230, 230))
            health_r = health_s.get_rect(midleft=(info_rect.left + 20, info_rect.centery + 18))
            self.display_surface.blit(health_s, health_r)

            # Instructions (highlight R)
            instr = "Press R to Restart — any other key or click to Exit"
            instr_s = self.font.render(instr, True, (200, 200, 200))
            instr_r = instr_s.get_rect(center=(WINDOW_WIDTH // 2, info_rect.bottom + 36))
            self.display_surface.blit(instr_s, instr_r)

            pygame.display.update()

            if end_time is not None and pygame.time.get_ticks() >= end_time:
                return False

            self.clock.tick(30)

    def reset(self):
        """Reset game state to start a fresh run without recreating the window."""
        # Clear sprite groups
        self.all_sprites.empty()
        self.collision_sprites.empty()
        self.enemy_sprites.empty()
        self.bullet_sprites.empty()

        # Recreate player, gun, and collision sprites
        self.player = Player((400, 300), self.all_sprites, self.collision_sprites)
        self.gun = Gun((0, 0), self.player, self.all_sprites)
        for i in range(6):
            x, y = randint(0, WINDOW_WIDTH), randint(0, WINDOW_HEIGHT)
            CollisionSprite((x, y), '0.png', (self.all_sprites, self.collision_sprites))

        # Reset waves and timers
        self.wave = 1
        self.enemies_per_wave = 3
        self.wave_countdown_active = False
        self.wave_countdown = 0.0
        self.next_wave_size = 0

        # Reset player and game state
        self.player_health = 100
        self.score = 0
        self.time_left = 120.0
        self.game_over_flag = False
        self.paused = False

        # Spawn initial enemies
        self.spawn_enemies(self.enemies_per_wave)

# This must be at the very bottom, flush to the left!
if __name__ == "__main__":
    game = Game()
    game.run()