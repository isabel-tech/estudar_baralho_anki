import pyautogui
import time

print("Posicione o cursor sobre o botão desejado. Você tem 5 segundos...")
time.sleep(5)  # Aguarde 5 segundos para posicionar o mouse
print("A posição do mouse é:", pyautogui.position())
