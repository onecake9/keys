import requests
import time
import subprocess
import sys
from datetime import datetime, timezone, timedelta

# === ТВОИ НАСТРОЙКИ ===
BOT_TOKEN = "6058767827:AAGU1k2X4M5zm0P_ZH2WPE1Ckra_N8yXVfs"
CHAT_ID = "-1002395064456"
ADDRESSES = [
    "19YZECXj3SxEZMoUeJ1yiPsw8xANe7M7QR"
]
LOCAL_TZ = timezone(timedelta(hours=5))  # Казахстан / UTC+5
CHECK_INTERVAL = 1
HEADERS = {"User-Agent": "MempoolTracker"}

# === TELEGRAM ===
def notify_telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        payload = {"chat_id": CHAT_ID, "text": msg}
        requests.post(url, data=payload, timeout=10)
    except Exception as e:
        print(f"⚠️ Ошибка Telegram: {e}")

# === ЗАПУСК ВТОРОГО СКРИПТА ===
def run_rckangaroo(pubkey):
    try:
        # Используем stdbuf для снятия буферизации вывода (Linux/macOS)
        cmd = [
            "stdbuf", "-oL", "./rckangaroo",
            "-dp", "16",
            "-gpu", "035",
            "-pubkey", pubkey,
            "-range", "70",
            "-start", "200000000000000000"
        ]
        
        print(f"🚀 Запуск rckangaroo для ключа: {pubkey}")
        print(f"🔑 Публичный ключ: {pubkey}")
        print("🛑 Мониторинг транзакций остановлен")
        print("-" * 60)

        notify_telegram(f"🚀 Запущен rckangaroo для ключа:\n{pubkey}\n🛑 Мониторинг остановлен")

        print("📊 Прогресс будет отображаться в реальном времени:")
        print("=" * 60)

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )

        private_key_found = False
        found_private_key = ""

        for line in iter(process.stdout.readline, ''):
            if line:
                line = line.strip()
                print(line, flush=True)  # Показываем прогресс немедленно

                # Поиск приватного ключа
                if "PRIVATE KEY:" in line.upper() or "KEY FOUND" in line.upper():
                    private_key_found = True
                    found_private_key = line
                    
                    success_msg = f"🎉 ПРИВАТНЫЙ КЛЮЧ НАЙДЕН! 🎉\n\n"
                    success_msg += f"🔑 Публичный ключ: {pubkey}\n"
                    success_msg += f"🔐 {line}\n\n"
                    success_msg += f"⏰ Время: {datetime.now(LOCAL_TZ).strftime('%Y-%m-%d %H:%M:%S')}"

                    print("\n" + "🎉" * 30)
                    print(success_msg)
                    print("🎉" * 30)

                    notify_telegram(success_msg)
                    break

        return_code = process.wait()

        print("\n" + "=" * 60)
        if private_key_found:
            print("🎊 УСПЕХ! Приватный ключ найден!")
            final_msg = "✅ rckangaroo успешно завершен!\n🎉 Приватный ключ найден и отправлен в Telegram!"
            notify_telegram(final_msg)
        elif return_code == 0:
            print("✅ rckangaroo завершился успешно (без нахождения ключа)")
            notify_telegram("✅ rckangaroo завершился успешно (ключ не найден)")
        else:
            print(f"❌ rckangaroo завершился с кодом: {return_code}")
            notify_telegram(f"❌ rckangaroo завершился с кодом: {return_code}")

        return private_key_found

    except KeyboardInterrupt:
        print("\n🛑 Получен сигнал остановки...")
        try:
            process.terminate()
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        print("🛑 Процесс rckangaroo остановлен")
        return False

    except Exception as e:
        error_msg = f"❌ Ошибка запуска rckangaroo: {e}"
        print(error_msg)
        notify_telegram(error_msg)
        return False


# === АЛЬТЕРНАТИВНЫЙ СПОСОБ (если первый не работает) ===
def run_rckangaroo_alternative(pubkey):
    try:
        cmd = [
            "./rckangaroo",
            "-dp", "16", 
            "-gpu", "035",
            "-pubkey", pubkey,
            "-range", "70",
            "-start", "200000000000000000"
        ]
        
        print(f"🚀 Запуск rckangaroo для ключа: {pubkey}")
        print(f"🔑 Публичный ключ: {pubkey}")
        print("🛑 Мониторинг транзакций остановлен")
        print("-" * 60)
        
        notify_telegram(f"🚀 Запущен rckangaroo для ключа:\n{pubkey}\n🛑 Мониторинг остановлен")
        
        # Способ 2: Использование pty для эмуляции терминала с мониторингом
        import pty
        import os
        import select
        
        master, slave = pty.openpty()
        
        process = subprocess.Popen(
            cmd,
            stdin=slave,
            stdout=slave,
            stderr=slave,
            close_fds=True
        )
        
        os.close(slave)
        
        print(f"📊 Вывод rckangaroo с мониторингом (PID: {process.pid}):")
        print("=" * 60)
        
        private_key_found = False
        found_private_key = ""
        
        try:
            while True:
                # Проверяем, есть ли данные для чтения
                ready, _, _ = select.select([master], [], [], 0.1)
                
                if ready:
                    try:
                        data = os.read(master, 1024).decode('utf-8', errors='ignore')
                        if data:
                            print(data, end='')
                            sys.stdout.flush()
                            
                            # Ищем приватный ключ в выводе
                            lines = data.split('\n')
                            for line in lines:
                                if "Private Key:" in line or "PRIVATE KEY FOUND" in line.upper() or "KEY FOUND" in line.upper():
                                    private_key_found = True
                                    found_private_key = line.strip()
                                    
                                    # Отправляем SMS в Telegram о найденном ключе
                                    success_msg = f"🎉 ПРИВАТНЫЙ КЛЮЧ НАЙДЕН! 🎉\n\n"
                                    success_msg += f"🔑 Публичный ключ: {pubkey}\n"
                                    success_msg += f"🔐 {found_private_key}\n\n"
                                    success_msg += f"⏰ Время: {datetime.now(LOCAL_TZ).strftime('%Y-%m-%d %H:%M:%S')}"
                                    
                                    print("\n" + "🎉" * 30)
                                    print(success_msg)
                                    print("🎉" * 30)
                                    
                                    notify_telegram(success_msg)
                                    break
                                    
                    except OSError:
                        break
                
                # Проверяем, завершился ли процесс
                if process.poll() is not None:
                    # Читаем оставшиеся данные
                    try:
                        while True:
                            ready, _, _ = select.select([master], [], [], 0.1)
                            if not ready:
                                break
                            data = os.read(master, 1024).decode('utf-8', errors='ignore')
                            if not data:
                                break
                            print(data, end='')
                            sys.stdout.flush()
                            
                            # Проверяем последние данные на наличие ключа
                            lines = data.split('\n')
                            for line in lines:
                                if "Private Key:" in line or "PRIVATE KEY FOUND" in line.upper() or "KEY FOUND" in line.upper():
                                    private_key_found = True
                                    found_private_key = line.strip()
                                    
                                    success_msg = f"🎉 ПРИВАТНЫЙ КЛЮЧ НАЙДЕН! 🎉\n\n"
                                    success_msg += f"🔑 Публичный ключ: {pubkey}\n"
                                    success_msg += f"🔐 {found_private_key}\n\n"
                                    success_msg += f"⏰ Время: {datetime.now(LOCAL_TZ).strftime('%Y-%m-%d %H:%M:%S')}"
                                    
                                    print("\n" + "🎉" * 30)
                                    print(success_msg)
                                    print("🎉" * 30)
                                    
                                    notify_telegram(success_msg)
                                    break
                                    
                    except OSError:
                        pass
                    break
                    
        except KeyboardInterrupt:
            print("\n🛑 Получен сигнал остановки...")
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            print("🛑 Процесс rckangaroo остановлен")
            return False
        finally:
            os.close(master)
        
        return_code = process.poll()
        print("\n" + "=" * 60)
        if private_key_found:
            print("🎊 УСПЕХ! Приватный ключ найден!")
            final_msg = f"✅ rckangaroo успешно завершен!\n🎉 Приватный ключ найден и отправлен в Telegram!"
            notify_telegram(final_msg)
        elif return_code == 0:
            print("✅ rckangaroo завершился успешно (без нахождения ключа)")
            notify_telegram("✅ rckangaroo завершился успешно (ключ не найден)")
        else:
            print(f"❌ rckangaroo завершился с кодом: {return_code}")
            notify_telegram(f"❌ rckangaroo завершился с кодом: {return_code}")
        
        return private_key_found
        
    except Exception as e:
        error_msg = f"❌ Ошибка запуска rckangaroo: {e}"
        print(error_msg)
        notify_telegram(error_msg)
        return False

# === ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ===
def fetch_txs(address):
    try:
        url = f"https://mempool.space/api/address/{address}/txs"
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code == 200:
            return r.json()
        elif r.status_code == 429:
            print(f"⚠️ 429 Too Many Requests для {address}")
    except Exception as e:
        print(f"⚠️ Ошибка запроса: {e}")
    return []

def is_outgoing(tx, address):
    return any(vin.get("prevout", {}).get("scriptpubkey_address") == address for vin in tx.get("vin", []))

def extract_pubkeys_from_outgoing(tx, address):
    """Извлекает публичные ключи только из исходящих транзакций"""
    pubkeys = []
    
    # Проверяем каждый вход в транзакции
    for vin in tx.get("vin", []):
        # Проверяем, принадлежит ли этот вход нашему адресу
        prevout_address = vin.get("prevout", {}).get("scriptpubkey_address")
        if prevout_address != address:
            continue  # Пропускаем входы, не принадлежащие нашему адресу
        
        # Ищем в witness данных (SegWit транзакции)
        for item in vin.get("witness", []):
            if len(item) == 66 and (item.startswith("02") or item.startswith("03")):
                pubkeys.append(item)
            elif len(item) == 130 and item.startswith("04"):
                pubkeys.append(item)
        
        # Ищем в ScriptSig (P2PKH и другие legacy транзакции)
        scriptsig = vin.get("scriptsig", "")
        if scriptsig:
            # ScriptSig в P2PKH имеет формат: <signature> <pubkey>
            # Публичный ключ обычно идет вторым элементом
            scriptsig_asm = vin.get("scriptsig_asm", "")
            if scriptsig_asm:
                parts = scriptsig_asm.split()
                for part in parts:
                    # Проверяем сжатые ключи (66 символов)
                    if len(part) == 66 and (part.startswith("02") or part.startswith("03")):
                        pubkeys.append(part)
                    # Проверяем несжатые ключи (130 символов)
                    elif len(part) == 130 and part.startswith("04"):
                        pubkeys.append(part)
    
    return pubkeys

def format_time(unixtime):
    dt = datetime.fromtimestamp(unixtime, tz=timezone.utc).astimezone(LOCAL_TZ)
    return dt.strftime("%Y-%m-%d %H:%M:%S (UTC+5)")

# === ЗАПУСК ===
print("🔍 Запуск трекера BTC-адресов через Mempool...\n")
print("📤 Поиск публичных ключей ТОЛЬКО в исходящих транзакциях")

# запоминаем все старые транзакции по каждому адресу
seen = {addr: set(tx["txid"] for tx in fetch_txs(addr)) for addr in ADDRESSES}

monitoring_active = True
start_time = time.time()
TIMEOUT_SECONDS = 5

# Функция для получения ключа из последней ИСХОДЯЩЕЙ транзакции
def get_last_outgoing_transaction_pubkey(address):
    try:
        txs = fetch_txs(address)
        print(f"🔍 Проверяем {len(txs)} транзакций для адреса {address}")
        
        for i, tx in enumerate(txs):
            txid = tx["txid"]
            print(f"  📋 Транзакция {i+1}: {txid}")
            
            # Проверяем только исходящие транзакции
            is_outgoing_tx = is_outgoing(tx, address)
            print(f"    {'📤' if is_outgoing_tx else '📥'} {'Исходящая' if is_outgoing_tx else 'Входящая'} транзакция")
            
            if not is_outgoing_tx:
                print(f"    ⏭️ Пропускаем входящую транзакцию")
                continue
            
            # Ищем публичные ключи только в исходящих транзакциях
            pubkeys = extract_pubkeys_from_outgoing(tx, address)
            
            if pubkeys:
                print(f"    🎯 Найдено ключей в исходящей транзакции: {len(pubkeys)}")
                for j, key in enumerate(pubkeys):
                    print(f"      🔑 Ключ {j+1}: {key}")
                return pubkeys[0]  # Возвращаем первый найденный ключ
            else:
                print(f"    ❌ Ключи не найдены в исходящей транзакции")
        
        print(f"❌ Не найдено ключей в исходящих транзакциях адреса {address}")
        return None
        
    except Exception as e:
        print(f"⚠️ Ошибка получения последней исходящей транзакции: {e}")
        return None

while monitoring_active:
    try:
        # Проверяем таймаут
        if time.time() - start_time > TIMEOUT_SECONDS:
            print(f"⏰ Прошло {TIMEOUT_SECONDS} секунд без новых ключей")
            print("🔍 Поиск ключа в последней исходящей транзакции...")
            
            # Ищем ключ в последней исходящей транзакции каждого адреса
            found_key = None
            for addr in ADDRESSES:
                pubkey = get_last_outgoing_transaction_pubkey(addr)
                if pubkey:
                    found_key = pubkey
                    print(f"✅ Найден ключ из последней исходящей транзакции адреса {addr}")
                    break
            
            if found_key:
                monitoring_active = False
                run_rckangaroo(found_key)
                print("\n" + "="*60)
                print("🏁 Работа завершена после выполнения rckangaroo")
                sys.exit(0)
            else:
                print("❌ Не найдено ключей в последних исходящих транзакциях")
                print("🏁 Завершение работы")
                sys.exit(1)
        
        for addr in ADDRESSES:
            if not monitoring_active:
                break
                
            txs = fetch_txs(addr)
            for tx in txs:
                txid = tx["txid"]
                if txid in seen[addr]:
                    continue
                
                if is_outgoing(tx, addr):
                    timestamp = tx.get("timestamp", int(time.time()))
                    time_str = format_time(timestamp)
                    pubkeys = extract_pubkeys_from_outgoing(tx, addr)
                    
                    msg = f"🚨 Исходящая транзакция!\n"
                    msg += f"📤 Адрес: {addr}\n"
                    msg += f"🔗 TXID: {txid}\n"
                    msg += f"⏰ Время в мемпуле: {time_str}\n"
                    
                    if pubkeys:
                        msg += f"🔑 Найдено {len(pubkeys)} публичных ключей в исходящей транзакции"
                        print(msg + "\n" + "="*60)
                        for i, key in enumerate(pubkeys):
                            print(f"🔑 Ключ {i+1}: {key}")
                        notify_telegram(msg)
                        
                        # Останавливаем мониторинг и запускаем rckangaroo для первого найденного ключа
                        monitoring_active = False
                        
                        # Запускаем с мониторингом вывода для поиска приватного ключа
                        # Если первый способ не работает, замените на run_rckangaroo_alternative(pubkeys[0])
                        key_found = run_rckangaroo(pubkeys[0])
                        
                        print("\n" + "="*60)
                        if key_found:
                            print("🎊 Работа завершена - ПРИВАТНЫЙ КЛЮЧ НАЙДЕН!")
                        else:
                            print("🏁 Работа завершена после выполнения rckangaroo")
                        sys.exit(0)
                        
                    else:
                        msg += "❌ Публичные ключи не найдены в исходящей транзакции"
                        print(msg + "\n" + "-"*60)
                        notify_telegram(msg)
                
                seen[addr].add(txid)
        
        if monitoring_active:
            time.sleep(CHECK_INTERVAL)
        
    except KeyboardInterrupt:
        print("\n🛑 Остановлено пользователем.")
        monitoring_active = False
        break

print("🏁 Работа завершена.")