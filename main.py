"""
N-Body Gravitational Simulator
--------------------------------
Controls
  Left-click         - place a body (opens mass dialog)
  Right-click        - delete nearest body
  Space              - pause / resume
  + / -              - speed up / slow down
  C                  - clear all bodies

Run:
  python main.py
"""

from app import App

if __name__ == "__main__":
    App().run()
