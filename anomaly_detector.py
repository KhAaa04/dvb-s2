import statistics

class AnomalyDetector:
    def __init__(self, baseline_snr=25.9):
        self.baseline_snr = baseline_snr
        self.snr_warning_threshold = 3.0  # Падение SNR на 3 дБ - это предупреждение
        self.critical_flag = False        
        # Переменные для автоматического определения эталонной скорости
        self.calibration_data = []
        self.is_calibrated = False
        self.expected_ts_rate = None
        self.calibration_data = []
        self.is_calibrated = False
        self.expected_ts_rate = None
        self.calibration_attempts = 0 # НОВАЯ СТРОКА        
    def _calibrate(self, ts_rate):
        self.calibration_attempts += 1 # Считаем попытки
        if ts_rate > 0:
            self.calibration_data.append(ts_rate)
            
        if len(self.calibration_data) >= 5:
            self.expected_ts_rate = statistics.median(self.calibration_data)
            self.is_calibrated = True
            print(f"\n[СИСТЕМА] Калибровка завершена. Эталонная скорость TS: {self.expected_ts_rate:.0f} пак/с")
        elif self.calibration_attempts > 10: # Если прошло 10 секунд, а данных нет
            print("\n[СИСТЕМА] Калибровка не удалась (нет пакетов).")
            self.is_calibrated = True
            self.expected_ts_rate = 0
    def analyze(self, metrics):
        if not metrics:
            return "UNKNOWN", ["Нет данных от приёмника"]

        anomalies = []
        status = "NORMAL"
        
        ts_rate = metrics.get("ts_rate", 0)

        # 1. Этап калибровки
        if not self.is_calibrated:
            # Если Lock уже потерян, не ждем калибровки
            if not metrics.get("lock", False):
                return "CRITICAL", ["Потеря синхронизации (Lock = False) во время калибровки"]
            
            self._calibrate(ts_rate)
            return "CALIBRATING", ["Сбор эталонных данных..."]
        # Если скорость упала до нуля после калибровки
        if self.is_calibrated and ts_rate == 0:
            anomalies.append("Скорость TS равна нулю (нет данных)")
            status = "CRITICAL"
        # 2. Проверка потери синхронизации (Критично)
        if not metrics.get("lock", False):
            anomalies.append("Потеря синхронизации (Lock = False)")
            status = "CRITICAL"

        # 3. Проверка падения SNR
        current_snr = metrics.get("snr", 0)
        snr_drop = self.baseline_snr - current_snr
        
        if snr_drop > self.snr_warning_threshold:
            anomalies.append(f"Снижение SNR (текущий: {current_snr:.2f}, падение: {snr_drop:.2f} дБ)")
            if status != "CRITICAL":
                status = "WARNING"

        # 4. Проверка ошибок FEC и BBFRAME (Критично, если появились)
        if metrics.get("delta_fec_errors", 0) > 0:
            anomalies.append(f"Появление новых ошибок FEC: {metrics['delta_fec_errors']}")
            self.critical_flag = True # Запоминаем, что была критическая ошибка
            
        if metrics.get("delta_bbframe_dropped", 0) > 0:
            anomalies.append(f"Отброшены BBFRAME: {metrics['delta_bbframe_dropped']}")
            self.critical_flag = True

        # Если критическая ошибка уже была, статус остается CRITICAL
        if self.critical_flag:
            status = "CRITICAL"

        # 5. Проверка падения скорости полезной нагрузки (MPEG-TS)
        # Если скорость упала более чем на 50% от эталона (и это не первый опрос)
        if self.expected_ts_rate and ts_rate > 0:
            threshold = self.expected_ts_rate * 0.5
            if ts_rate < threshold and status != "CRITICAL":
                anomalies.append(f"Аномально низкая скорость TS ({ts_rate:.0f} пак/с, ожидалось ~{self.expected_ts_rate:.0f})")
                status = "WARNING"
                
        # 6. Обработка обнуления скорости (если приёмник замер)
        if ts_rate == 0 and status != "CRITICAL":
             anomalies.append("Скорость TS упала до нуля (возможна остановка потока)")
             status = "CRITICAL"
        # Проверка частотного смещения (признак внешнего воздействия)
        freq_offset = abs(metrics.get("freq_offset_hz", 0.0))
        if freq_offset > 1000: # Порог 1 кГц
            anomalies.append(f"Обнаружено частотное смещение: {freq_offset:.1f} Гц")
            if status != "CRITICAL":
                status = "WARNING"
        return status, anomalies
