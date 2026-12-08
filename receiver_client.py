import requests
import time
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ReceiverClient:
    def __init__(self, url="http://localhost:9004"):
        self.url = url
        self.session = requests.Session()
        self.prev_metrics = None

    def get_metrics(self):
        try:
            response = self.session.get(self.url, timeout=2)
            response.raise_for_status()
            raw_data = response.json()
            if not raw_data:
                return None

            current_time = time.time()
            
            # Базовые метрики
            metrics = {
                "timestamp": current_time,
                "lock": raw_data.get("lock", False),
                "snr": raw_data.get("snr", 0.0),
                "coarse_freq_corr": raw_data.get("plsync", {}).get("coarse_freq_corr", False),
                "freq_offset_hz": raw_data.get("plsync", {}).get("freq_offset_hz", 0.0),                
                # Сырые накопительные счетчики
                "sof_count_raw": raw_data.get("plsync", {}).get("sof_count", 0),
                "fec_errors_raw": raw_data.get("fec", {}).get("errors", 0),
                "bbframe_dropped_raw": raw_data.get("bbframes", {}).get("dropped", 0),
                "bbframe_gaps_raw": raw_data.get("bbframes", {}).get("gaps", 0),
                "ts_packets_raw": raw_data.get("mpeg-ts", {}).get("packets", 0),
                "ts_errors_raw": raw_data.get("mpeg-ts", {}).get("errors", 0),
            }

            # Расчет дельт и скоростей (если есть предыдущие данные)
            if self.prev_metrics:
                dt = current_time - self.prev_metrics["timestamp"]
                
                # Защита от деления на ноль, если запросы пришли слишком быстро
                if dt > 0:
                    metrics["ts_rate"] = (metrics["ts_packets_raw"] - self.prev_metrics["ts_packets_raw"]) / dt
                    metrics["sof_rate"] = (metrics["sof_count_raw"] - self.prev_metrics["sof_count_raw"]) / dt
                    metrics["delta_fec_errors"] = metrics["fec_errors_raw"] - self.prev_metrics["fec_errors_raw"]
                    metrics["delta_bbframe_dropped"] = metrics["bbframe_dropped_raw"] - self.prev_metrics["bbframe_dropped_raw"]
                    metrics["delta_ts_errors"] = metrics["ts_errors_raw"] - self.prev_metrics["ts_errors_raw"]
                else:
                    metrics.update({"ts_rate": 0, "sof_rate": 0, "delta_fec_errors": 0, "delta_bbframe_dropped": 0, "delta_ts_errors": 0})
            else:
                # При первом запуске дельт нет
                metrics.update({"ts_rate": 0, "sof_rate": 0, "delta_fec_errors": 0, "delta_bbframe_dropped": 0, "delta_ts_errors": 0})

            self.prev_metrics = metrics.copy()
            return metrics

        except requests.exceptions.ConnectionError:
            return None
        except Exception as e:
            logging.error(f"Ошибка: {e}")
            return None

# Тестовый запуск (выполняется только если запустить receiver_client.py напрямую)
if __name__ == "__main__":
    client = ReceiverClient()
    while True:
        data = client.get_metrics()
        if data:
            print(f"SNR: {data['snr']:.2f} | TS rate: {data['ts_rate']:.0f} пак/с | Новых FEC ошибок: {data['delta_fec_errors']}")
        else:
            print("Нет соединения с dvbs2-rx...")
        time.sleep(1)
