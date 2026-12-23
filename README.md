# 바탕화면 동물 (desktop-pet)

Windows 작업 표시줄 위를 돌아다니는 도트 동물입니다. 고래, 벌, 햄스터, 펭귄, 원숭이, 토끼 중에서 고를 수 있습니다.

*Pixel-art pets that live on your Windows taskbar: whale, bee, hamster, penguin, monkey and rabbit. The UI is in Korean.*

![동물과 진화 단계](docs/pets.png)

## 설치

Windows 11과 Python 3.11 이상이 필요합니다. PowerShell에서 차례로 실행합니다.

```powershell
git clone https://github.com/kisscea4/desktop-pet.git
cd desktop-pet
python -m pip install -r requirements.txt
python autostart.py on
python autostart.py run
```

`autostart.py on`은 로그인할 때 자동으로 뜨게 등록합니다. 한 번만 띄우려면 마지막 두 줄 대신 `pythonw pet.py`를 실행하세요.

## 사용법

| 동작 | 결과 |
|---|---|
| 클릭 | 쓰다듬기 |
| 더블클릭 | 깨우고 재주 부리기 |
| 끌어서 놓기 | 그 모니터의 작업 표시줄 위로 떨어짐 |
| 오른쪽 클릭 | 동물, 색, 크기, 모습, 다니는 곳, 알림, 조용히 하기, 1시간 숨기기, 종료 |

| 동물 | 재주 |
|---|---|
| 고래 | 파도 타고 점프 |
| 벌 | 8자 비행 |
| 햄스터 | 쳇바퀴 굴리기 |
| 펭귄 | 배로 미끄러지기 |
| 원숭이 | 나무에 올라 바나나 따기 |
| 토끼 | 당근 뽑기 |

- 가끔 스스로 재주를 부리고, 한참 놀면 잠깐 낮잠을 잡니다.
- 함께 지낸 시간이 30분, 3시간, 10시간이 되면 진화합니다.
- 전체 화면 프로그램(발표, 영상)이 앞에 있으면 숨습니다.

동물마다 다섯 가지 색이 있고, 고른 색은 동물별로 기억합니다.

![색](docs/colors.png)

## 알림

오른쪽 클릭 → **알림**에서 켜고 끕니다. 소리는 나지 않고 말풍선으로만 알립니다. 말풍선 모양은 동물마다 다릅니다.

![동물별 말풍선](docs/bubbles.png)

| 알림 | 내용 | 처음 상태 |
|---|---|---|
| 정각 | 평일 9~18시 정각 | 켜짐 |
| 점심·퇴근 | 직접 입력한 시간. 퇴근은 10분 전에도 | 꺼짐 |
| 쉬는 시간 | 50분 동안 쉬지 않고 PC를 쓰면 | 꺼짐 |
| 타이머 | 5·10·25분 | 필요할 때 시작 |
| 메모 | 적어 둔 시간에 한 줄 메모 | 필요할 때 입력 |

- **조용히 하기**로 1시간이나 오늘 하루 동안 모든 알림을 멈춥니다.
- 조용히 하거나 숨어 있는 동안 끝난 타이머와 메모는 나중에 알려 줍니다. 나머지 알림은 건너뜁니다.

## 제거

```powershell
python autostart.py off
```

동물을 오른쪽 클릭해 **종료**한 뒤 폴더를 지우면 됩니다.

## 개인정보

인터넷에 연결하지 않고, 아무 정보도 모으거나 보내지 않습니다. 설정과 메모는 폴더 안의 `settings.json`에만 저장됩니다. 쉬는 시간 알림은 마지막으로 키보드나 마우스를 쓴 시각만 보고, 무엇을 입력했는지는 보지 않습니다.

## 시험

```powershell
python -m unittest test_pet test_reminders
```

## 라이선스

[MIT](LICENSE)
