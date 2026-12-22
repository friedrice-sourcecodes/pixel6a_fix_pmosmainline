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

현재 GS101 커널에는 SYS_SLEEP 준비 코드가 있습니다. deep은 exynos_pmu.gs101_deep 기본값이 0이어서 차단됩니다. Bluejay에서 검증하기 전에는 이 값을 켜지 않습니다. 새 부팅 이미지에는 mem_sleep_default=s2idle을 지정했습니다. 현재 선택된 모드는 /sys/power/mem_sleep의 대괄호로 확인합니다.

처음에는 화면을 끈 뒤 유휴 시간을 기다리고 /sys/power/suspend_stats/success 증가와 dmesg의 PM suspend entry/exit를 확인하세요. 기기가 깨어나는지, 통화와 알람이 유지되는지 확인한 뒤 배터리 방전을 비교합니다. USB 연결은 측정에 영향을 줄 수 있습니다. s2idle의 실제 소비 전력과 deep의 재개 동작은 Bluejay에서 추가 검증이 필요합니다.

## 참고 자료

- [KDE PowerDevil 설정](https://github.com/KDE/powerdevil/blob/master/PowerDevilProfileSettings.kcfg)
- [KDE PowerDevil 절전 처리](https://github.com/KDE/powerdevil/blob/master/daemon/actions/bundled/suspendsession.cpp)
- [GS101 커널](https://github.com/Rocho-EL-Locho/linux-gs101)
