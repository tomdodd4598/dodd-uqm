import data
import game
import pygame as pg
import save


def main():
    pg.init()
    try:
        data.load()
        game.init()
        save.load_game('game')
        game.loop()
        save.save_game()
    finally:
        pg.quit()


if __name__ == '__main__':
    main()
