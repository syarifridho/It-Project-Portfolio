import requests

BLYNK_TOKEN = ""

BASE_URL = (
    "https://blynk.cloud/external/api/update"
)

def send_pin(pin, value):

    try:

        response = requests.get(
            BASE_URL,
            params={
                "token": BLYNK_TOKEN,
                pin: value
            },
            timeout=5
        )

        print(
            f"{pin} = {value} | HTTP {response.status_code}"
        )

    except Exception as e:

        print(
            f"Error {pin}: {e}"
        )


def update_blynk(
        amplitude,
        motion,
        fuzzy_score,
        status,
        today_count,
        tenang_percentage
):

    send_pin("V0", status)
    send_pin("V1", amplitude)
    send_pin("V2", motion)
    send_pin("V3", fuzzy_score)
    send_pin("V4", today_count)
    send_pin("V5", tenang_percentage)