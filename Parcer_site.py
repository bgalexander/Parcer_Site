import time
import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from selenium.webdriver.chrome.options import Options


def parse_kaspersky_partners():
    # URL с параметрами фильтрации
    url = "https://locator.kaspersky.com/b2b/?locale=ru&filter_UF_COUNTRY=a0Ea000000GlK9HEAV&filter_UF_STATE=a0Ra000000AMx5qEAD&filter_ADDRESS=&filter_ADDRESS_S=&filter_ADDRESS_W=&filter_ADDRESS_N=&filter_ADDRESS_E=&filter_UF_ACCOUNTNAME=&set_filter=%D0%9F%D0%BE%D0%B8%D1%81%D0%BA"

    # Настройки Chrome
    chrome_options = Options()
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")

    # Для отладки - запускаем с видимым браузером
    # chrome_options.add_argument("--headless=new")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=chrome_options
    )

    try:
        print("Загрузка страницы...")
        driver.get(url)
        time.sleep(5)  # Даем время для загрузки

        # Проверяем наличие CAPTCHA
        if "captcha" in driver.page_source.lower():
            print("Обнаружена CAPTCHA! Требуется ручное вмешательство.")
            input("Решите CAPTCHA в браузере и нажмите Enter...")

        # Прокрутка страницы для загрузки всех данных
        print("Прокрутка страницы для загрузки всех партнеров...")
        last_height = driver.execute_script("return document.body.scrollHeight")
        scroll_attempts = 0
        max_attempts = 30

        while scroll_attempts < max_attempts:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)
            new_height = driver.execute_script("return document.body.scrollHeight")

            if new_height == last_height:
                scroll_attempts += 1
                print(f"Попытка {scroll_attempts}/{max_attempts} - новые данные не загрузились")
            else:
                scroll_attempts = 0
                last_height = new_height

        # Получаем HTML после полной загрузки
        soup = BeautifulSoup(driver.page_source, "html.parser")

        # Парсинг партнёров
        partners = soup.find_all("div", class_="d-flex flex-column partner-item")
        print(f"Найдено поставщиков: {len(partners)}")

        all_data = []

        for i, partner in enumerate(partners, 1):
            name_tag = partner.find("h3")
            name = name_tag.get_text(strip=True) if name_tag else "—"

            address_tag = partner.find("div", class_="articles-list")
            address = address_tag.get_text(strip=True) if address_tag else "—"

            site_tag = partner.find("div", class_="website")
            website = site_tag.get_text(strip=True) if site_tag else "—"

            cert_tags = partner.find_all("div", class_="cert-wrapper")
            certifications = [c.get_text(strip=True) for c in cert_tags]

            all_data.append({
                "name": name,
                "address": address,
                "website": website,
                "certifications": ", ".join(certifications)
            })

            print(f"{i}. {name} | {address} | {website} | {certifications}")

        # Сохранение в CSV
        with open("kaspersky_partners_all.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["name", "address", "website", "certifications"])
            writer.writeheader()
            for row in all_data:
                writer.writerow(row)

        print(f"Данные сохранены в kaspersky_partners_all.csv")

        return all_data

    except Exception as e:
        print(f"Произошла ошибка: {e}")
        return []
    finally:
        driver.quit()


if __name__ == "__main__":
    print("=== Парсер Kaspersky Locator ===")
    data = parse_kaspersky_partners()

    if data:
        print("\nПервые 5 результатов:")
        for i, item in enumerate(data[:5], 1):
            print(f"\nПартнер #{i}:")
            print(f"Название: {item['name']}")
            print(f"Адрес: {item['address']}")
            print(f"Сайт: {item['website']}")
            print(f"Сертификации: {item['certifications']}")
    else:
        print("Не удалось получить данные о партнерах")
