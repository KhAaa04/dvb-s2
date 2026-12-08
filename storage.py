import csv
import os
import time

class DataStorage:
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
            
        # Имена файлов с текущей датой и временем
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        self.csv_filename = os.path.join(self.data_dir, f"metrics_{timestamp}.csv")
        self.event_filename = os.path.join(self.data_dir, f"events_{timestamp}.log")
        
        # Инициализация CSV (записываем заголовки)
        self.csv_headers = [
            "timestamp", "status", "snr", "lock", 
            "ts_rate", "delta_fec_errors", "delta_bbframe_dropped"
        ]
        with open(self.csv_filename, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(self.csv_headers)
            
        print(f"[СИСТЕМА] Данные сохраняются в: {self.csv_filename}")
        print(f"[СИСТЕМА] Журнал событий: {self.event_filename}")

    def save_metrics(self, metrics, status):
        """Сохраняет текущие метрики в CSV"""
        if not metrics:
            return
            
        # Защита от None в значениях
        snr_val = metrics.get("snr")
        snr_str = f"{snr_val:.2f}" if snr_val is not None else ""
        
        ts_rate_val = metrics.get("ts_rate")
        ts_rate_str = f"{ts_rate_val:.0f}" if ts_rate_val is not None else ""
            
        with open(self.csv_filename, mode='a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(metrics["timestamp"])),
                status,
                snr_str,
                metrics.get("lock", False),
                ts_rate_str,
                metrics.get("delta_fec_errors", 0),
                metrics.get("delta_bbframe_dropped", 0)
            ])
    def log_event(self, status, issues):
        """Записывает аномалии в текстовый лог"""
        if not issues:
            return
            
        with open(self.event_filename, mode='a') as f:
            time_str = time.strftime('%Y-%m-%d %H:%M:%S')
            f.write(f"[{time_str}] СТАТУС: {status}\n")
            for issue in issues:
                f.write(f"  - {issue}\n")
            f.write("-" * 40 + "\n")
