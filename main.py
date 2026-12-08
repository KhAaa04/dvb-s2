import time
from receiver_client import ReceiverClient
from anomaly_detector import AnomalyDetector
from storage import DataStorage

def main():
    client = ReceiverClient()
    detector = AnomalyDetector(baseline_snr=25.98)
    storage = DataStorage()
    
    print("\nЗапуск мониторинга DVB-S2...")
    print("Ожидание данных от dvbs2-rx (http://localhost:9004)...\n")

    last_status = None

    try:
        while True:
            metrics = client.get_metrics()
            
            if metrics:
                status, issues = detector.analyze(metrics)
                
                # Сохраняем данные в CSV при каждом опросе (если не калибровка)
                if status != "CALIBRATING":
                    storage.save_metrics(metrics, status)
                
                # Выводим в консоль
                snr_print = f"{metrics['snr']:.2f}" if metrics.get('snr') is not None else "N/A"
                rate_print = f"{metrics['ts_rate']:.0f}" if metrics.get('ts_rate') is not None else "0"
                print(f"[{time.strftime('%H:%M:%S')}] Статус: {status} | SNR: {snr_print} дБ | TS rate: {rate_print}")                
                # Если статус изменился на WARNING или CRITICAL (или внутри них появились новые ошибки)
                if status in ["WARNING", "CRITICAL"] and (status != last_status or issues):
                    storage.log_event(status, issues)
                    for issue in issues:
                        print(f"  [!] {issue}")
                        
                last_status = status
            else:
                print("\rНет соединения с приёмником. Проверьте, запущен ли dvbs2-rx...", end="")
                
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nМониторинг остановлен пользователем.")

if __name__ == "__main__":
    main()
