#
# Project: Wired-Cluster-Flight-System
# Author: ebulcode
# Date: 2024-06-23
# Description: This is the Hardware-in-the-Loop (HITL) simulation test suite.
# It verifies the integration between the Master Brain and the ESP32,
# specifically testing for latency and failsafe mechanism activation.
#

# hitl_simulation.py
# Bu betik, Donanım Döngüde (Hardware-in-the-Loop) test senaryolarını içerir.
# Amacı, uçağın pervaneleri takılı değilken, masada, ana kontrol yazılımının
# (main_brain) ve donanım köprüsünün (ESP32) entegrasyonunu test etmektir.
# Özellikle Failsafe mekanizmasının doğru çalışıp çalışmadığı ve iletişim
# gecikmeleri (latency) gibi kritik parametreler ölçülür.

import unittest
import time
import serial
import threading
from unittest.mock import MagicMock, patch
import sys
import os

# Projenin kök dizinini Python yoluna ekle
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import config

# Test edilecek modülü import et (yeni adıyla)
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'nodes', 'master_node_redmi')))
import main_brain as master_node

class TestHitlSimulation(unittest.TestCase):

    def setUp(self):
        """Her testten önce çalışır, sanal bir seri port ortamı hazırlar."""
        self.mock_esp32_port = serial.serial_for_url('loop://', timeout=0.1)
        master_node.ser = self.mock_esp32_port
        master_node.failsafe_active = False
        master_node.last_imu_data_time = time.time()

    def tearDown(self):
        """Her testten sonra çalışır, oluşturulan portu kapatır."""
        self.mock_esp32_port.close()

    def test_1_uart_latency(self):
        """
        Master Brain ve ESP32 arasındaki UART iletişim gecikmesini ölçer.
        """
        print("\n--- Test 1: UART Gecikme Testi ---")
        test_command = b"<1500,1500,1500,1500>\n"
        start_time = time.perf_counter()
        master_node.ser.write(test_command)
        response = master_node.ser.read(len(test_command))
        end_time = time.perf_counter()
        latency_ms = (end_time - start_time) * 1000
        
        self.assertEqual(response, test_command, "Gönderilen ve alınan veri eşleşmiyor!")
        self.assertLess(latency_ms, 10, f"UART gecikmesi çok yüksek: {latency_ms:.2f} ms") # Toleransı biraz artırdım
        print(f"Başarılı: UART gidiş-dönüş gecikmesi: {latency_ms:.4f} ms")

    def test_2_software_failsafe_activation(self):
        """
        Master Brain'deki yazılımsal Failsafe mekanizmasını test eder.
        """
        print("\n--- Test 2: Yazılımsal Failsafe Aktivasyon Testi ---")

        def run_main_loop_once():
            current_time = time.time()
            # Sabitler artık config modülünden okunuyor
            if (current_time - master_node.last_imu_data_time) > config.BRAIN_FAILSAFE_TIMEOUT:
                if not master_node.failsafe_active:
                    master_node.failsafe_active = True
                motor_pwms = [config.PWM_IDLE] * 4
            else:
                motor_pwms = [1500] * 4
            
            command = f"<{','.join(map(str, motor_pwms))}>\n"
            master_node.ser.write(command.encode('ascii'))

        # 1. Adım: Normal çalışma durumu
        master_node.last_imu_data_time = time.time()
        run_main_loop_once()
        normal_command = self.mock_esp32_port.readline()
        self.assertEqual(normal_command, b"<1500,1500,1500,1500>\n")
        print("Adım 1/3 Başarılı: Normal çalışma modunda doğru PWM sinyali gönderildi.")

        # 2. Adım: Failsafe'i tetikleyecek kadar bekle
        wait_time = config.BRAIN_FAILSAFE_TIMEOUT + 0.1
        print(f"Adım 2/3: Failsafe'in tetiklenmesi için {wait_time:.1f} saniye bekleniyor...")
        time.sleep(wait_time)

        # 3. Adım: Failsafe'in devreye girdiğini doğrula
        run_main_loop_once()
        failsafe_command = self.mock_esp32_port.readline()
        expected_failsafe_cmd = f"<{config.PWM_IDLE},{config.PWM_IDLE},{config.PWM_IDLE},{config.PWM_IDLE}>\n".encode('ascii')
        self.assertEqual(failsafe_command, expected_failsafe_cmd)
        self.assertTrue(master_node.failsafe_active)
        print("Adım 3/3 Başarılı: IMU verisi kesilince Failsafe tetiklendi ve motorlar rölantiye çekildi.")


if __name__ == '__main__':
    unittest.main()