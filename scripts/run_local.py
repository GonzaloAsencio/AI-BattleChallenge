"""
Local self-play test. Runs one full game between two random agents.
Usage: python scripts/run_local.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from kaggle_environments import make
import main


def run_game():
    env = make("cabt", debug=True)
    result = env.run([main.agent, main.agent])
    final = result[-1]
    p0_reward = final[0]["reward"]
    p1_reward = final[1]["reward"]
    print(f"Game finished. Player 0 reward: {p0_reward} | Player 1 reward: {p1_reward}")
    if p0_reward == 1:
        print("Player 0 wins!")
    elif p1_reward == 1:
        print("Player 1 wins!")
    else:
        print("Draw!")


if __name__ == "__main__":
    run_game()
