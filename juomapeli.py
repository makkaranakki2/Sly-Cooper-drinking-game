import pygame
import random
import math
from pathlib import Path
import sys


def resource_path(filename):
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return str(base_path / filename)

pygame.init()

screen = pygame.display.set_mode((700, 700))
pygame.display.set_caption("Juomapeli")

clock = pygame.time.Clock()

running = True
started = False
game_over = False
last_scored = None
wheel_result = None
win_screen_started = None
wheel_spin_started = None
win_screen_delay = 1000
wheel_spin_duration = 3000
wheel_final_rotation = 0
bonus_wheel_result = None
bonus_wheel_started = None
bonus_wheel_announcement_duration = 1000
bonus_wheel_spin_duration = 2500
bonus_wheel_duration = bonus_wheel_announcement_duration + bonus_wheel_spin_duration + 500
bonus_wheel_final_rotation = 0
drink_started = None
drink_announcement_duration = 1000
bonus_wheel_pending = False
wheel_values = [1, 2, 3, 4, 5]
wheel_weights = [50, 20, 15, 10, 5]

matti_img = pygame.transform.smoothscale(pygame.image.load(resource_path("matti.png")).convert_alpha(), (130, 130))
helmi_img = pygame.transform.smoothscale(pygame.image.load(resource_path("helmi.png")).convert_alpha(), (130, 130))
pikkumatti_img = pygame.transform.smoothscale(pygame.image.load(resource_path("matti_lapsi.png")).convert_alpha(), (130, 130))
pikkuhelmi_img = pygame.transform.smoothscale(pygame.image.load(resource_path("helmi_lapsi.png")).convert_alpha(), (130, 130))

chars = [("matti", matti_img), ("helmi", helmi_img), ("pikkumatti", pikkumatti_img), ("pikkuhelmi", pikkuhelmi_img)]
scores = {"matti": 0, "helmi": 0, "pikkumatti": 0, "pikkuhelmi": 0}
name_colors = {
    "matti": (70, 150, 255),
    "helmi": (50, 210, 100),
    "pikkumatti": (255, 130, 190),
    "pikkuhelmi": (180, 100, 255),
}
drink_amounts = {}
gamble_player = None
gamble_result = None

button_rect = pygame.Rect((screen.get_width() - 360) // 2, 20, 360, 75)
spin_rect = pygame.Rect((screen.get_width() - 260) // 2, screen.get_height() - 90, 260, 65)
gamble_rect = pygame.Rect((screen.get_width() - 260) // 2, screen.get_height() - 100, 260, 36)
reset_rect = pygame.Rect((screen.get_width() - 260) // 2, screen.get_height() - 55, 260, 45)
start_y = 560
lane_x = {"matti": 70, "helmi": 70, "pikkumatti": 70, "pikkuhelmi": 70}


def draw_centered_parts(parts, font, center):
    rendered = [font.render(text, True, color) for text, color in parts]
    x = center[0] - sum(text.get_width() for text in rendered) // 2
    for text in rendered:
        screen.blit(text, (x, center[1] - text.get_height() // 2))
        x += text.get_width()


def draw_wheel(center, radius, rotation):
    wheel_colors = [
        (70, 130, 220),
        (60, 170, 100),
        (220, 100, 150),
        (150, 90, 210),
        (220, 160, 60),
    ]
    label_font = pygame.font.SysFont(None, max(30, round(radius * 0.24)))
    total_weight = sum(wheel_weights)
    sector_start = -180 + rotation

    for value, weight, color in zip(wheel_values, wheel_weights, wheel_colors):
        sector_angle = 360 * weight / total_weight
        middle_angle = sector_start + sector_angle / 2
        points = [center]
        steps = max(2, round(sector_angle / 4))
        for step in range(steps + 1):
            angle = math.radians(sector_start + step * sector_angle / steps)
            points.append((
                round(center[0] + radius * math.cos(angle)),
                round(center[1] + radius * math.sin(angle)),
            ))
        pygame.draw.polygon(screen, color, points)
        pygame.draw.polygon(screen, (255, 255, 255), points, 3)

        label_radius = radius * 0.62
        label_angle = math.radians(middle_angle)
        label = label_font.render(f"{value}x", True, (255, 255, 255))
        label_center = (
            round(center[0] + label_radius * math.cos(label_angle)),
            round(center[1] + label_radius * math.sin(label_angle)),
        )
        screen.blit(label, label.get_rect(center=label_center))
        sector_start += sector_angle

    pygame.draw.circle(screen, (255, 255, 255), center, radius, 4)
    pointer_half_width = max(18, round(radius * 0.11))
    pointer_height = max(24, round(radius * 0.14))
    pygame.draw.polygon(
        screen,
        (255, 255, 255),
        [
            (center[0] - pointer_half_width, center[1] - radius - pointer_height),
            (center[0] + pointer_half_width, center[1] - radius - pointer_height),
            (center[0], center[1] - radius + pointer_height // 2),
        ],
    )


def wheel_rotation_for_result(result):
    total_weight = sum(wheel_weights)
    sector_start = -180
    for value, weight in zip(wheel_values, wheel_weights):
        sector_angle = 360 * weight / total_weight
        if value == result:
            middle_angle = sector_start + sector_angle / 2
            return 360 * 5 + (-90 - middle_angle) % 360
        sector_start += sector_angle
    raise ValueError(f"Unknown wheel result: {result}")


while running:
    now = pygame.time.get_ticks()
    if drink_started is not None and now - drink_started >= drink_announcement_duration:
        drink_started = None
        if bonus_wheel_pending:
            bonus_wheel_pending = False
            bonus_wheel_started = now
    if bonus_wheel_started is not None and now - bonus_wheel_started >= bonus_wheel_duration:
        bonus_wheel_started = None
    if (
        game_over
        and drink_started is None
        and bonus_wheel_started is None
        and not bonus_wheel_pending
        and win_screen_started is None
    ):
        win_screen_started = now

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if not started:
                if button_rect.collidepoint(event.pos):
                    started = True
            elif drink_started is not None or bonus_wheel_started is not None:
                pass
            elif game_over:
                now = pygame.time.get_ticks()
                if wheel_spin_started is None:
                    if (
                        win_screen_started is not None
                        and now - win_screen_started >= win_screen_delay
                        and spin_rect.collidepoint(event.pos)
                    ):
                        wheel_result = random.choices(
                            wheel_values,
                            weights=wheel_weights,
                            k=1,
                        )[0]
                        wheel_spin_started = now
                        wheel_final_rotation = wheel_rotation_for_result(wheel_result)
                elif now - wheel_spin_started >= wheel_spin_duration:
                    if gamble_player is not None and gamble_result is None and gamble_rect.collidepoint(event.pos):
                        gamble_result = "double" if random.random() < 0.5 else "nothing"
                    elif reset_rect.collidepoint(event.pos):
                        scores = {"matti": 0, "helmi": 0, "pikkumatti": 0, "pikkuhelmi": 0}
                        drink_amounts = {}
                        game_over = False
                        last_scored = None
                        wheel_result = None
                        win_screen_started = None
                        wheel_spin_started = None
                        wheel_final_rotation = 0
                        bonus_wheel_result = None
                        bonus_wheel_started = None
                        bonus_wheel_final_rotation = 0
                        drink_started = None
                        bonus_wheel_pending = False
                        gamble_player = None
                        gamble_result = None
            else:
                if button_rect.collidepoint(event.pos):
                    chosen = random.choice(["matti", "helmi", "pikkumatti", "pikkuhelmi"])
                    last_scored = chosen
                    scores[chosen] += 1

                    if random.random() < 0.20:
                        eligible = [name for name, score in scores.items() if score > 0]
                        reduced = random.choice(eligible)
                        scores[reduced] -= 1

                    if random.random() < 0.50:
                        drink_started = pygame.time.get_ticks()
                        if random.random() < 0.20:
                            bonus_wheel_result = random.choices(
                                wheel_values,
                                weights=wheel_weights,
                                k=1,
                            )[0]
                            bonus_wheel_pending = True
                            bonus_wheel_final_rotation = wheel_rotation_for_result(bonus_wheel_result)

                    if scores[chosen] >= 10:
                        winner = max(scores, key=scores.get)
                        drink_amounts = {name: scores[winner] - scores[name] for name in scores if name != winner}
                        eligible_gamblers = [name for name, amount in drink_amounts.items() if amount > 0]
                        gamble_player = (
                            random.choice(eligible_gamblers)
                            if eligible_gamblers and random.random() < 0.10
                            else None
                        )
                        gamble_result = None
                        game_over = True
                        win_screen_started = None

    screen.fill((30, 30, 30))

    if not started:
        pygame.draw.rect(screen, (0, 180, 80), button_rect)
        font = pygame.font.SysFont(None, 48)
        text = font.render("Aloita", True, (255, 255, 255))
        screen.blit(text, text.get_rect(center=button_rect.center))
    else:
        gap = 20
        total_width = sum(img.get_width() for _, img in chars) + gap * (len(chars) - 1)
        start_x = (screen.get_width() - total_width) // 2
        bottom_y = screen.get_height() - 200
        level_height = 35

        for name, img in chars:
            y_offset = scores[name] * level_height
            char_x = start_x
            char_y = bottom_y - y_offset - 20

            screen.blit(img, (char_x, char_y))
            if name == last_scored:
                outline_rect = pygame.Rect(char_x - 4, char_y - 4, img.get_width() + 8, img.get_height() + 8)
                pygame.draw.rect(screen, name_colors[name], outline_rect, width=4)
            score_text = pygame.font.SysFont(None, 36).render(str(scores[name]), True, (255, 255, 255))
            score_rect = score_text.get_rect(center=(char_x + img.get_width() // 2, char_y + img.get_height() + 32))
            screen.blit(score_text, score_rect)
            start_x += img.get_width() + gap

        if drink_started is not None:
            if ((pygame.time.get_ticks() - drink_started) // 150) % 2 == 0:
                title_font = pygame.font.SysFont(None, 100)
                title = title_font.render("JUO!", True, (255, 80, 80))
                screen.blit(title, title.get_rect(center=screen.get_rect().center))
        elif bonus_wheel_started is not None:
            panel_rect = pygame.Rect(
                20,
                20,
                screen.get_width() - 40,
                screen.get_height() - 40,
            )

            elapsed = pygame.time.get_ticks() - bonus_wheel_started
            if elapsed < bonus_wheel_announcement_duration:
                if (elapsed // 150) % 2 == 0:
                    title_font = pygame.font.SysFont(None, 80)
                    title = title_font.render("BONUS PYÖRÄ!!!", True, (255, 255, 0))
                    screen.blit(title, title.get_rect(center=panel_rect.center))
            else:
                wheel_elapsed = elapsed - bonus_wheel_announcement_duration
                progress = min(wheel_elapsed / bonus_wheel_spin_duration, 1)
                eased_progress = 1 - (1 - progress) ** 3
                rotation = bonus_wheel_final_rotation * eased_progress
                wheel_center = (screen.get_width() // 2, screen.get_height() // 2)
                draw_wheel(wheel_center, 185, rotation)

                if wheel_elapsed >= bonus_wheel_spin_duration:
                    result_font = pygame.font.SysFont(None, 42)
                    result = result_font.render(f"{bonus_wheel_result}x", True, (255, 255, 0))
                    screen.blit(result, result.get_rect(center=(panel_rect.centerx, panel_rect.bottom - 65)))
        elif game_over:
            if pygame.time.get_ticks() - win_screen_started >= win_screen_delay:
                panel_rect = pygame.Rect(
                    20,
                    25,
                    screen.get_width() - 40,
                    screen.get_height() - 50,
                )
                pygame.draw.rect(screen, (0, 0, 0), panel_rect, border_radius=12)

                winner = max(scores, key=scores.get)
                title_font = pygame.font.SysFont(None, 64)
                draw_centered_parts(
                    [(winner, name_colors[winner]), (" on paras!", (255, 255, 0))],
                    title_font,
                    (panel_rect.centerx, panel_rect.y + 65),
                )

                if wheel_spin_started is None:
                    draw_wheel((screen.get_width() // 2, screen.get_height() // 2 - 30), 140, 0)
                    pygame.draw.rect(screen, (0, 180, 80), spin_rect, border_radius=8)
                    spin_font = pygame.font.SysFont(None, 42)
                    spin_text = spin_font.render("SPIN", True, (255, 255, 255))
                    screen.blit(spin_text, spin_text.get_rect(center=spin_rect.center))
                else:
                    elapsed = pygame.time.get_ticks() - wheel_spin_started
                    progress = min(elapsed / wheel_spin_duration, 1)
                    eased_progress = 1 - (1 - progress) ** 3
                    rotation = wheel_final_rotation * eased_progress
                    draw_wheel((screen.get_width() // 2, screen.get_height() // 2 - 30), 140, rotation)

                    if elapsed >= wheel_spin_duration:
                        result_font = pygame.font.SysFont(None, 42)
                        result_text = result_font.render(f"Kertoimeksi: {wheel_result}x", True, (255, 255, 0))
                        screen.blit(result_text, result_text.get_rect(center=(panel_rect.centerx, 480)))

                        loser_font = pygame.font.SysFont(None, 36)
                        loser_y = 505
                        for name in sorted(drink_amounts):
                            amount = drink_amounts[name] * wheel_result
                            if name == gamble_player:
                                if gamble_result == "double":
                                    amount *= 2
                                elif gamble_result == "nothing":
                                    amount = 0
                            draw_centered_parts(
                                [(name, name_colors[name]), (f" juo {amount}", (255, 255, 255))],
                                loser_font,
                                (panel_rect.centerx, loser_y),
                            )
                            loser_y += 28

                        if gamble_player is not None:
                            if gamble_result is None:
                                pygame.draw.rect(screen, (180, 120, 0), gamble_rect, border_radius=8)
                                gamble_font = pygame.font.SysFont(None, 30)
                                draw_centered_parts(
                                    [(gamble_player, name_colors[gamble_player]), (": tuplaa tai nolla", (255, 255, 255))],
                                    gamble_font,
                                    gamble_rect.center,
                                )
                            else:
                                result_label = "tuplasi!" if gamble_result == "double" else "sai nollan!"
                                gamble_text = pygame.font.SysFont(None, 30).render(
                                    f"{gamble_player} {result_label}", True, name_colors[gamble_player]
                                )
                                screen.blit(gamble_text, gamble_text.get_rect(center=gamble_rect.center))

                        pygame.draw.rect(screen, (180, 0, 0), reset_rect, border_radius=8)
                        font = pygame.font.SysFont(None, 42)
                        reset_text = font.render("Uudelleen", True, (255, 255, 255))
                        screen.blit(reset_text, reset_text.get_rect(center=reset_rect.center))
        else:
            pygame.draw.rect(screen, (0, 180, 80), button_rect)
            font = pygame.font.SysFont(None, 40)
            text = font.render("Mennään eteenpäin", True, (255, 255, 255))
            screen.blit(text, text.get_rect(center=button_rect.center))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
