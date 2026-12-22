# Bluejay 절전

화면 꺼짐과 시스템 절전은 별도 동작입니다. Plasma의 PowerDevil은 입력 유휴 시간을 기준으로 elogind에 절전을 요청합니다. 앱의 절전 방지 요청이 있으면 절전이 지연될 수 있습니다.

## 기본값

| 전원 상태 | 화면 꺼짐 | 시스템 절전 |
| --- | --- | --- |
| 배터리 | 유휴 60초 | 유휴 120초 |
| 배터리 부족 | 유휴 30초 | 유휴 90초 |
| 충전 중 | 유휴 600초 | 유휴 900초 |

기기 패키지는 /etc/xdg/powerdevilrc에 기본값을 설치합니다. 사용자별 powerdevilrc가 있으면 해당 값이 우선합니다. 전원 버튼으로 화면을 끈 뒤에도 PowerDevil의 유휴 시간이 지나야 합니다.

기존 계정에서 적용하려면 Plasma 사용자로 실행하고 로그아웃한 뒤 다시 로그인합니다.

    bluejay-suspend-policy --apply

기존 사용자 설정 파일은 powerdevilrc.bluejay-before로 한 번 백업합니다. 복구하려면 이 백업을 powerdevilrc로 되돌리고 다시 로그인합니다. 설정과 커널 상태는 다음 명령으로 확인합니다.

    bluejay-suspend-policy --status

## 커널 절전

GS101 커널의 `gs101_deep` 초기값은 0입니다. Bluejay 부팅 정책은 이를 활성화해 deep을 기본으로 선택합니다. 다음 명령으로 정책을 변경할 수 있습니다.

    bluejay-deep-mode --status
    sudo bluejay-deep-mode --enable
    sudo bluejay-deep-mode --disable

`--enable`은 deep을 기본으로 복구합니다. `--disable`은 재부팅 후에도 s2idle을 사용합니다. 모뎀 수신과 전원 버튼 깨우기를 실기기에서 확인한 뒤 일상 사용에 적용하세요.

2026-12-22 실기기 시험에서 Wi-Fi 라디오를 끈 상태로 RTC 예약 후 약 26초간 deep에 진입하고 복귀했습니다. GS101 저장 오류는 0이었습니다. Wi-Fi 연결 상태에서는 패킷으로 약 1초 만에 깨어났고, 스캔 중에는 bcmdhd가 `-EBUSY`로 suspend를 거부했습니다. Wi-Fi 재연결은 시험 후 복원했습니다. 전원 버튼과 모뎀 수신에 의한 deep 복귀, 장시간 전력은 아직 검증하지 않았습니다.

Wi-Fi 로그에는 멀티캐스트 수신이 나타났습니다. 모든 패킷이 깨우기를 일으킨다는 뜻은 아닙니다. 일반 네트워크 패킷과 실제 알림을 커널에서 구분하기는 어렵습니다. [KUnifiedPush](https://github.com/KDE/kunifiedpush)는 지원 앱의 푸시를 전달합니다. 암호화된 연결의 keepalive와 알림 데이터는 일반적인 Wi-Fi 패킷 필터로 구분할 수 없습니다. [Linux WoWLAN 인터페이스](https://code.googlesource.com/linux/torvalds/linux/+/5eff55d725a4e0dc6fc7709c4b1ca4fe40588d07/include/net/cfg80211.h)는 패킷 패턴 등의 조건을 지원하지만, Bluejay 펌웨어의 지원 여부는 확인이 필요합니다. 알림 센터에 표시할 내용을 판별하려면 보통 CPU와 앱이 먼저 깨어나야 합니다. 푸시 연결만 허용하는 방법은 별도 검증이 필요합니다.

## Wi-Fi 절전과 연결 복구

[Oriole의 Wi-Fi 절전 도구](https://github.com/Rocho-EL-Locho/oriole-system/blob/main/src/wifi-sleep-mode)를 참고해 Bluejay용 `bluejay-wifi-sleep-mode`와 elogind 훅을 추가했습니다. bcmdhd의 `SETSUSPENDMODE 1`은 펌웨어 패킷 필터와 절전 설정을 요청합니다. 복귀 시 `0`으로 되돌립니다. NetworkManager가 재연결 중이면 제한된 횟수만큼 재시도합니다.

필터는 알림 센터 이벤트를 판별하지 못합니다. 일반 유니캐스트도 깨울 수 있고 멀티캐스트 수신은 절전 중 제한될 수 있습니다. 실제 지원 여부는 펌웨어와 네트워크에 따라 다릅니다. 알림만 전달하려면 앱이 지원하는 푸시 서비스와 별도의 네트워크 조건이 필요합니다.

elogind 255가 절전 전에 자체적으로 mem_sleep을 선택하는 것을 확인했습니다. 절전 정책 훅은 그 뒤 부팅 정책에 따라 deep 또는 s2idle을 적용합니다. NetworkManager가 훅 실행 전에 모바일 연결을 내릴 수 있어 디스패처가 활성 프로필을 추적하고 복귀 시 해당 연결만 재활성화합니다.

실기기에서 필터 활성화와 해제 로그, s2idle 진입과 Wi-Fi·모바일 재연결을 확인했습니다. USB 연결 상태의 시험은 약 0.5초 만에 복귀했습니다. 마지막 `pm_wakeup_irq`는 `cp2ap_wakeup`으로 확인됐습니다. 이 결과만으로 Wi-Fi가 깨웠다고 판단할 수 없습니다. 실제 알림 수신에 따른 깨우기와 장시간 대기 전력은 미검증입니다.

## 알람

KClock의 `--no-powerdevil` 옵션은 절전 깨우기를 비활성화합니다. 이 포팅의 KClock 패키지는 해당 강제 옵션을 제거해 PowerDevil과 연결합니다. 임시 알람 생성, 다음 예약 조회, 삭제를 실기기에서 확인했습니다. 실제 벨소리 출력과 파일 선택 UI는 추가 확인이 필요합니다.

PowerDevil의 타이머가 `/proc/<pid>/fdinfo`에서 `clockid: 0`이면 깨어 있는 동안만 만료됩니다. 절전 깨우기에는 `CLOCK_REALTIME_ALARM` 권한이 필요합니다. PowerDevil 실행 파일에 파일 capability를 부여하는 시험은 Wayland와 D-Bus 초기화를 깨뜨려 되돌렸습니다. 이 포팅은 별도 실행 파일에만 `CAP_WAKE_ALARM`을 부여합니다. 보조 프로그램은 Unix 소켓으로 제한된 타이머 명령을 받아 설정하고, PowerDevil은 일반 권한을 유지합니다. 실행 파일은 wheel 그룹으로 제한됩니다. 패키지 설치 후 capability 설정에 실패하면 일반 타이머로 대체될 수 있습니다.

실기기에서 PowerDevil의 유효 capability가 0이고 보조 프로그램만 깨우기 권한을 갖는 것을 확인했습니다. KClock 임시 예약에서 `clockid: 8`과 예약 시간을 확인했고, 보조 프로그램 타이머의 만료와 해제도 확인했습니다. 임시 예약을 제거했습니다. 알람이 없는 KClock 데몬의 종료는 정상 동작입니다. 실제 KClock 벨소리와 deep 복귀를 함께 확인하는 시험은 남아 있습니다.

처음에는 화면을 끈 뒤 유휴 시간을 기다리고 /sys/power/suspend_stats/success 증가와 dmesg의 PM suspend entry/exit를 확인하세요. 기기가 깨어나는지, 통화와 알람이 유지되는지 확인한 뒤 배터리 방전을 비교합니다. USB 연결은 측정에 영향을 줄 수 있습니다. s2idle의 실제 소비 전력과 deep의 재개 동작은 Bluejay에서 추가 검증이 필요합니다.

## 참고 자료

- [KDE PowerDevil 설정](https://github.com/KDE/powerdevil/blob/master/PowerDevilProfileSettings.kcfg)
- [KDE PowerDevil 절전 처리](https://github.com/KDE/powerdevil/blob/master/daemon/actions/bundled/suspendsession.cpp)
- [GS101 커널](https://github.com/Rocho-EL-Locho/linux-gs101)


### 화면 복구 후 deep 재검증 (2026-12-22)

- TE 동기화 화면 패치 적용 후 가로줄이 사라진 것을 실기기에서 확인했습니다.
- Wi-Fi를 끈 시험에서 RTC 예약 후 약 26초에 복귀했습니다.
- Wi-Fi 연결과 bcmdhd 절전 필터를 유지한 시험은 3회 제한 중 첫 재시험에서 16초간 deep에 머물렀습니다. 앞선 진입 한 번은 OOB 깨움 잠금으로 `-EBUSY`가 발생했습니다.
- `CLOCK_REALTIME_ALARM` 타이머는 Wi-Fi를 분리한 시험에서 약 20초 후 복귀하고 만료 이벤트 1회를 전달했습니다. KClock 벨소리 재생은 별도 검증이 필요합니다.
- GS101 저장 오류는 0이었습니다. Wi-Fi와 모바일 연결을 복원했고 기본 정책은 s2idle로 유지했습니다.
- 전원 버튼과 실제 전화·문자 수신에 의한 deep 깨움 및 장시간 전력은 아직 검증하지 않았습니다.

### OOB 잠금 사전 준비 시험 (2026-12-22)

기존 bcmdhd는 `DHD_USE_PM_SLEEP` 빌드에서 `SETSUSPENDMODE 1` 요청을 받고도 실제 설정 전에 반환했습니다. `bcmdhd-prepare-suspend.diff`는 기존 절전 설정 경로를 호출하도록 수정합니다. 복귀 시 `0`으로 복원합니다. 훅은 사전 설정 후 2초간 기다려 짧은 깨움 잠금이 해제될 시간을 줍니다.

r335 실기기에서 드라이버만 교체해 필터 설정 로그를 확인했습니다. Wi-Fi 연결 상태로 12초 RTC 예약 시험을 세 번 시행했고, 세 번 모두 `-EBUSY` 없이 deep에 진입했습니다. 경과 시간은 약 5초, 12초, 13초였습니다. 두 시험의 WAKEUP_STAT은 `0x20`, 한 시험은 `0x10`이었습니다. 조기 복귀 원인은 확정하지 못했습니다. OOB 잠금을 강제로 무시하지 않았습니다. 장시간 재현성 및 실제 전화 수신은 추가 검증이 필요합니다. 기본값은 s2idle로 복구했습니다.

### 깨움 IRQ 비교 (2026-12-22)

Wi-Fi 연결 상태에서 사전 설정 후 20초 RTC 시험을 3회 실시했습니다. 첫 시험은 약 3초 후 복귀했고 `dhdpcie_host_wake` IRQ 176과 `wlan_oob_irq_wake`가 각각 1회 증가했습니다. RTC IRQ는 증가하지 않았습니다. 두 번째와 세 번째는 각각 약 20초, 21초 후 복귀했고 RTC IRQ가 각각 1회 증가했습니다. Wi-Fi OOB IRQ와 모뎀 `cp2ap_wakeup` IRQ는 두 시험에서 증가하지 않았습니다. 세 시험 모두 deep 진입에 성공했습니다.

첫 시험은 Wi-Fi OOB 깨움과 일치합니다. 복귀 직후 bcmdhd 로그는 유니캐스트 1개, 멀티캐스트와 브로드캐스트 0개를 기록했습니다. 패킷의 애플리케이션이나 목적은 확인하지 못했습니다. 정상적인 깨움 신호를 차단하면 네트워크 수신을 잃을 수 있으므로 IRQ는 유지합니다. 시험 후 s2idle과 Wi-Fi 활성 모드를 복원했습니다.

## 알림 깨움 정책

기본 정책은 deep이며 `sudo bluejay-deep-mode --disable`로 s2idle에 복구할 수 있습니다. 전원 버튼의 gpio-keys와 RTC 알람 깨움 장치는 활성화되어 있습니다. 모뎀 전화·문자와 실제 KClock 알람의 deep 깨움은 실기기 검증이 남아 있습니다.

KUnifiedPush distributor가 실행 중이며 시스템 기본 제공자는 ntfy입니다. [KDE 설명](https://blogs.kde.org/2024/10/19/kunifiedpush-1-0-0-is-out/)과 [Linux WoWLAN 문서](https://wireless.docs.kernel.org/en/latest/en/users/documentation/wowlan.html)를 참고하세요. 현재 bcmdhd는 일반 유니캐스트에도 OOB로 깨울 수 있습니다. 기기에서 푸시 전용 필터의 동작은 확인되지 않았습니다. 푸시를 유지하려고 OOB를 강제로 비활성화하지 않았습니다. 알림 센터 이벤트는 CPU가 깨어 앱이 처리한 뒤에 알 수 있습니다. 푸시 서버 연결의 유지 패킷도 동일한 연결을 사용하므로 연결별 필터만으로 알림만 선별할 수 없습니다.

### 데스크톱 절전 경로 재검증

elogind의 Suspend 요청으로 deep 진입과 복귀를 확인했습니다. Wi-Fi와 GSM은 시험 후 다시 연결됐습니다. 이 시험은 RTC 복귀를 예약했으나 그 전에 복귀했습니다. 푸시 전용 깨움과 실제 전화·문자 수신을 검증한 결과는 아닙니다.

현재 KUnifiedPush distributor는 실행 중이지만 검사 시 연결된 TCP 소켓은 0개였습니다. 등록된 앱과 푸시 서버 연결이 있어야 푸시 도착을 시험할 수 있습니다. `bluejay-wake-status`는 주소를 출력하지 않고 절전 상태, 마지막 IRQ, 푸시 TCP 연결 수를 보여줍니다. 일반 사용자로 실행하면 다른 사용자의 프로세스 정보는 읽지 못할 수 있습니다.

bcmdhd의 기존 절전 필터는 유니캐스트를 허용합니다. 드라이버가 WoWLAN 지원 정보를 선언하는 부분은 있지만 현재 소스에서 푸시 전용 패턴을 펌웨어에 설정하는 경로는 확인하지 못했습니다. 암호화된 푸시 연결에서는 TCP 유지 패킷과 알림 데이터도 구분하기 어렵습니다. 선택 깨움이 검증되기 전까지 OOB와 모뎀, RTC, 전원 버튼 경로는 유지합니다.

### r335 재부팅 후 재확인

이번 RTC 시험에서는 `gs101_deep=0` 보호 조건 때문에
`gs101_slp_suspend`가 진입을 거부했습니다. PCI Wi-Fi 드라이버의
상태 저장 경고도 관찰됐습니다. 성공 횟수 0, 실패 횟수 1이며
시험 후 선택을 s2idle로 복원했습니다. GPU 렌더 노드와 모뎀 ONLINE은
확인했습니다. 실제 deep 체류는 확인되지 않았습니다.

### r335 절전 재시험

임시로 gs101_deep=1과 mem_sleep=deep을 선택한 RTC 시험에서
470개 레지스터 저장, 저장 오류 0, GS101 진입 횟수 1을 확인했습니다.
Wi-Fi 연결 중 약 2초 만에 복귀했으며 드라이버가 멀티캐스트 2개를
기록했습니다. Wi-Fi를 끈 시험도 약 5초 만에 복귀했습니다.
마지막 pm_wakeup_irq는 129이며 인터럽트 이름은 max170xx_battery입니다.
시험 전후 IRQ 증가량은 측정하지 않아 배터리 게이지가 복귀 원인인지
확정할 수 없습니다. 시험 후 Wi-Fi와 s2idle을 복원했습니다.

실기기의 /etc/local.d/bluejay-power.start는 s2idle을 강제하는 이전
버전입니다. 저장소의 스크립트는 bluejay-deep-mode --boot를 호출합니다.
조기 복귀 원인과 장시간 전력 검증 전에는 부팅 정책을 변경하지 않았습니다.
PCI Wi-Fi의 상태 저장 경고도 관찰됐습니다. 드라이버의 저장 상태
처리와 실제 복귀 동작을 추가 확인해야 합니다.
