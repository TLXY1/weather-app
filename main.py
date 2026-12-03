import ssl
import asyncio
import urllib3
import requests
from datetime import datetime, timezone, timedelta

# 跳过 SSL 证书验证，并屏蔽黄色警告
ssl._create_default_https_context = ssl._create_unverified_context
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

import flet as ft

# ==================== 配置区 ====================
API_KEY = "f3d3fbbe0a9b303e2769e8389325ea7c"

# 内置城市列表（可扩展）
CITIES = {
    "宁波": "Ningbo,cn",
    "杭州": "Hangzhou,cn",
    "上海": "Shanghai,cn",
    "北京": "Beijing,cn",
    "广州": "Guangzhou,cn",
    "深圳": "Shenzhen,cn",
    "成都": "Chengdu,cn",
    "武汉": "Wuhan,cn",
}

# 天气代码 -> Emoji 图标映射
WEATHER_ICONS = {
    "01d": "☀️", "01n": "🌙",  # 晴
    "02d": "🌤️", "02n": "🌙",  # 少云
    "03d": "⛅", "03n": "☁️",  # 多云
    "04d": "☁️", "04n": "☁️",  # 阴
    "09d": "🌧️", "09n": "🌧️",  # 阵雨
    "10d": "🌦️", "10n": "🌧️",  # 雷阵雨
    "11d": "⛈️", "11n": "⛈️",  # 雷雨
    "13d": "🌨️", "13n": "🌨️",  # 雪
    "50d": "🌫️", "50n": "🌫️",  # 雾
}

# 天气状况 -> 背景色映射
BG_COLORS = {
    "Clear": ft.Colors.AMBER_50,       # 晴天：暖黄
    "Clouds": ft.Colors.BLUE_GREY_50,  # 多云：灰蓝
    "Rain": ft.Colors.BLUE_50,         # 雨天：浅蓝
    "Drizzle": ft.Colors.BLUE_50,
    "Thunderstorm": ft.Colors.GREY_800,# 雷雨：深灰
    "Snow": ft.Colors.WHITE,           # 雪：白
    "Mist": ft.Colors.GREY_200,        # 雾：浅灰
    "Haze": ft.Colors.GREY_200,
    "Night": ft.Colors.BLUE_900,       # 夜晚：深蓝
}


# ==================== 数据获取 ====================
def fetch_weather(city_key):
    """获取当前天气 + 未来预报"""
    try:
        session = requests.Session()
        session.trust_env = False
        headers = {'Connection': 'close'}

        # 1. 当前天气
        url_now = f"https://api.openweathermap.org/data/2.5/weather?q={CITIES[city_key]}&appid={API_KEY}&units=metric&lang=zh_cn"
        now_data = session.get(url_now, timeout=8, verify=False, headers=headers).json()

        # 2. 5天/3小时预报（免费接口）
        url_forecast = f"https://api.openweathermap.org/data/2.5/forecast?q={CITIES[city_key]}&appid={API_KEY}&units=metric&lang=zh_cn"
        forecast_data = session.get(url_forecast, timeout=8, verify=False, headers=headers).json()

        # 解析当前天气
        temp = round(now_data['main']['temp'])
        humidity = now_data['main']['humidity']
        wind = now_data['wind']['speed']
        weather_main = now_data['weather'][0]['main']
        weather_desc = now_data['weather'][0]['description']
        icon_code = now_data['weather'][0]['icon']
        icon_emoji = WEATHER_ICONS.get(icon_code, "🌡️")

        # 判断是否夜晚（图标代码含 'n'）
        is_night = icon_code.endswith('n')

        # 紫外线（免费接口不返回，用 UV Index 接口补）
        uv = 3
        try:
            lat = now_data['coord']['lat']
            lon = now_data['coord']['lon']
            uv_url = f"https://api.openweathermap.org/data/2.5/uvi?lat={lat}&lon={lon}&appid={API_KEY}"
            uv_resp = session.get(uv_url, timeout=5, verify=False, headers=headers).json()
            uv = round(uv_resp.get('value', 3))
        except:
            pass

        # 日出日落
        tz = timezone(timedelta(seconds=now_data['timezone']))
        sunrise = datetime.fromtimestamp(now_data['sys']['sunrise'], tz).strftime('%H:%M')
        sunset = datetime.fromtimestamp(now_data['sys']['sunset'], tz).strftime('%H:%M')

        # 解析未来3天预报（每天取中午12点那条数据）
        forecast_3days = []
        seen_dates = set()
        for item in forecast_data.get('list', []):
            dt_str = item['dt_txt']  # 如 "2026-12-03 12:00:00"
            date_part = dt_str.split(' ')[0]
            hour_part = dt_str.split(' ')[1][:2]
            if date_part not in seen_dates and hour_part == '12':
                seen_dates.add(date_part)
                f_temp = round(item['main']['temp'])
                f_icon = WEATHER_ICONS.get(item['weather'][0]['icon'], "🌡️")
                f_desc = item['weather'][0]['description']
                weekday = ['周一','周二','周三','周四','周五','周六','周日'][datetime.strptime(date_part, '%Y-%m-%d').weekday()]
                forecast_3days.append({
                    "date": f"{date_part[5:]} {weekday}",
                    "temp": f"{f_temp}°C",
                    "icon": f_icon,
                    "desc": f_desc
                })
                if len(forecast_3days) >= 3:
                    break

        # 智能生活建议
        advice = []
        # 穿衣
        if temp >= 30: advice.append("👕 炎热，短袖短裤，注意防晒")
        elif 20 <= temp < 30: advice.append("👕 舒适，薄外套或长袖衬衫")
        elif 10 <= temp < 20: advice.append("👕 微凉，毛衣或夹克")
        else: advice.append("👕 寒冷，羽绒服，注意防寒")
        # 防晒
        if uv >= 6: advice.append("🧴 紫外线强，请涂防晒霜")
        # 晾晒
        if humidity > 85: advice.append("👔 湿度大，衣服难干，建议烘干")
        # 洗车
        has_rain = any(w['main'] in ['Rain','Drizzle','Thunderstorm'] for w in now_data['weather'])
        if has_rain: advice.append("🚗 近期有雨，别洗车！")
        else: advice.append("🚗 适合洗车")
        # 运动
        if wind > 8 or has_rain: advice.append("🏃 风大或有雨，适合室内运动")
        else: advice.append("🏃 适合户外运动")

        return {
            "temp": f"{temp}°C",
            "humidity": f"{humidity}%",
            "wind": f"{wind}m/s",
            "uv": f"{uv}级",
            "icon": icon_emoji,
            "desc": weather_desc,
            "weather_main": weather_main,
            "is_night": is_night,
            "advice": "\n".join(advice),
            "sunrise": sunrise,
            "sunset": sunset,
            "forecast": forecast_3days,
        }

    except Exception as e:
        print(f"获取天气数据失败: {e}")
        return None


# ==================== Flet 界面 ====================
def main(page: ft.Page):
    page.title = "气象预警"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20
    page.vertical_alignment = ft.MainAxisAlignment.START
    page.bgcolor = ft.Colors.WHITE

    # 顶部：城市选择 + 温度 + 天气图标
    def on_city_change(e: ft.Event[ft.DropdownM2]):
        refresh_data(None)

    city_dropdown = ft.DropdownM2(
        value="宁波",
        options=[ft.dropdownm2.Option(c) for c in CITIES.keys()],
        width=120,
        on_change=on_city_change,
    )

    temp_text = ft.Text("--°C", size=56, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900)
    weather_icon = ft.Text("🌡️", size=50)
    weather_desc = ft.Text("加载中...", size=18, color=ft.Colors.GREY_800)

    header_row = ft.Row([
        ft.Column([city_dropdown], alignment=ft.MainAxisAlignment.START),
        ft.Column([
            ft.Row([weather_icon, temp_text], vertical_alignment=ft.CrossAxisAlignment.CENTER),
            weather_desc
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True),
    ])

    # 中部：详细数据卡片
    def create_info_card(title, value, icon):
        return ft.Container(
            content=ft.Column([
                ft.Icon(icon, size=28, color=ft.Colors.BLUE_400),
                ft.Text(title, size=12, color=ft.Colors.GREY),
                ft.Text(value, size=15, weight=ft.FontWeight.BOLD)
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=12, border_radius=12, bgcolor=ft.Colors.WHITE, expand=True,
            shadow=ft.BoxShadow(blur_radius=5, color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK))
        )

    wind_card = create_info_card("风速", "--", ft.Icons.WIND_POWER)
    humidity_card = create_info_card("湿度", "--", ft.Icons.WATER_DROP)
    uv_card = create_info_card("紫外线", "--", ft.Icons.WB_SUNNY)
    details_row = ft.Row([wind_card, humidity_card, uv_card], spacing=12)

    # 未来3天预报
    forecast_title = ft.Text("未来3天预报", weight=ft.FontWeight.BOLD, size=16)
    forecast_container = ft.Row(spacing=12)

    def build_forecast_cards(forecast_list):
        forecast_container.controls.clear()
        for day in forecast_list:
            card = ft.Container(
                content=ft.Column([
                    ft.Text(day['date'], size=12, color=ft.Colors.GREY),
                    ft.Text(day['icon'], size=28),
                    ft.Text(day['temp'], size=14, weight=ft.FontWeight.BOLD),
                    ft.Text(day['desc'], size=11, color=ft.Colors.GREY_800),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=10, border_radius=10, bgcolor=ft.Colors.WHITE, expand=True,
                shadow=ft.BoxShadow(blur_radius=3, color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK))
            )
            forecast_container.controls.append(card)

    # 穿衣/生活建议
    advice_box = ft.Container(
        content=ft.Column([
            ft.Text("💡 智能生活建议", weight=ft.FontWeight.BOLD, size=16),
            ft.Text("加载中...", size=13, color=ft.Colors.GREY_800)
        ]),
        padding=15, border_radius=10, bgcolor=ft.Colors.BLUE_50, width=page.width
    )

    # 日出日落
    sun_info = ft.Row([
        ft.Icon(ft.Icons.WB_TWILIGHT, size=16),
        ft.Text("日出: --:--  日落: --:--", size=13)
    ], alignment=ft.MainAxisAlignment.CENTER)

    page.add(
        header_row, ft.Container(height=20),
        details_row, ft.Container(height=20),
        forecast_title, forecast_container, ft.Container(height=20),
        advice_box, ft.Container(height=15),
        sun_info
    )

    # ==================== 数据刷新 ====================
    def refresh_data(e):
        city_key = city_dropdown.value or "宁波"
        data = fetch_weather(city_key)
        if not data:
            weather_desc.value = "获取失败，请检查网络"
            page.update()
            return

        # 更新温度、图标、描述
        temp_text.value = data['temp']
        weather_icon.value = data['icon']
        weather_desc.value = data['desc']

        # 动态背景色
        if data['is_night']:
            page.bgcolor = BG_COLORS['Night']
            temp_text.color = ft.Colors.WHITE
            weather_desc.color = ft.Colors.WHITE_70  # 修复了这里的拼写
        else:
            page.bgcolor = BG_COLORS.get(data['weather_main'], ft.Colors.WHITE)
            temp_text.color = ft.Colors.BLUE_900
            weather_desc.color = ft.Colors.GREY_800

        # 更新数据卡片
        wind_card.content.controls[2].value = data['wind']
        humidity_card.content.controls[2].value = data['humidity']
        uv_card.content.controls[2].value = data['uv']

        # 更新未来预报
        build_forecast_cards(data['forecast'])

        # 更新建议
        advice_box.content.controls[1].value = data['advice']

        # 更新日出日落
        sun_info.controls[1].value = f"日出: {data['sunrise']}  日落: {data['sunset']}"

        page.update()

    # 初始加载
    refresh_data(None)

    # 每10分钟自动刷新
    async def auto_refresh():
        while True:
            await asyncio.sleep(600)
            refresh_data(None)

    page.run_task(auto_refresh)


if __name__ == "__main__":
    ft.run(main)