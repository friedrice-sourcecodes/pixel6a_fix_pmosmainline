# Pixel 6a Bluejay Nura / postmarketOS 포팅

Google Pixel 6a (bluejay, GS101)를 위한 실험용 메인라인 기반 포팅입니다. pmaports 전체 트리와 기기별 패치, 패키지, 설치 도구를 포함합니다.

## 빠른 시작

Linux 호스트에 Git, Python 3와 venv, sudo, fastboot, pmbootstrap의 빌드 의존성을 준비합니다. ARM64 패키지를 실행할 수 있도록 QEMU user와 binfmt 지원도 필요합니다. 디스크 공간과 메모리를 충분히 확보하세요. 커널과 Mesa의 첫 빌드는 오래 걸립니다.

```sh
git clone --branch bluejay-release-20261222 https://github.com/friedrice-sourcecodes/pixel6a_fix_pmosmainline.git
cd pixel6a_fix_pmosmainline
```

기기 전용 펌웨어 파일은 배포하지 않습니다. 사용 권한이 있는 로컬 Bluejay 펌웨어 파일을 준비하고 다음과 같이 지정합니다. 스크립트는 파일명과 APKBUILD의 SHA-512를 확인합니다. 일치하는 파일이 이미 패키지 디렉터리에 있으면 그대로 사용합니다.

```sh
export BLUEJAY_FIRMWARE_DIR=/path/to/your/extracted/bluejay-firmware
./install-bluejay.sh build
```

필요한 파일은 각 firmware-google-bluejay 패키지의 APKBUILD에 명시되어 있습니다. 다른 버전의 펌웨어는 체크섬이 달라 거부될 수 있습니다. Google의 [공장 이미지](https://developers.google.com/android/images)와 [드라이버 배포 페이지](https://developers.google.com/android/drivers)는 원본을 구하는 출발점입니다. 라이선스 조건을 확인하세요. 저장소에는 개인 보정값이나 Android 런타임을 넣지 않습니다.

빌드 결과는 .bluejay/images에 저장됩니다. 기본 계정은 nura, 비밀번호는 bluejay입니다. 새 이미지에서 SSH 데몬은 기본 비활성화됩니다. 비밀번호가 공개된 개발용 설정이므로 실제 사용 시 변경하세요.

부트로더가 잠금 해제된 Pixel 6a를 fastboot 모드에 연결한 후 다음 명령으로 기존 산출물을 설치합니다.

```sh
./install-bluejay.sh flash
```

빌드부터 플래시까지 한 번에 실행하려면 다음을 사용합니다.

```sh
./install-bluejay.sh install
```

플래시는 boot, vendor_boot, userdata, vbmeta를 변경합니다. userdata의 데이터가 지워집니다. 중요한 파일을 백업하고 복구용 순정 이미지를 준비하세요. 스크립트는 이미지 체크섬과 fastboot 제품명을 확인합니다. 기기의 모뎀 및 부트로더 펌웨어는 플래시하지 않습니다.

## 빌드와 설치 범위

설치 도구는 지정된 pmbootstrap 리비전을 로컬 가상 환경에 설치하고 이 저장소를 패키지 소스로 사용합니다. 작업 파일은 .bluejay에 둡니다. 패키지 빌드는 기존 빌드 결과를 재사용하는 lax 모드를 사용합니다. 병렬도는 기본 4이며 BLUEJAY_JOBS로 바꿀 수 있습니다.

```sh
BLUEJAY_JOBS=2 ./install-bluejay.sh build
```

펌웨어 스테이징만 다시 실행할 수도 있습니다.

```sh
python3 tools/bluejay/stage-firmware.py /path/to/your/extracted/bluejay-firmware
```

## 적용한 변경

| 영역 | 적용 과정과 현재 상태 |
| --- | --- |
| 화면 | GS101 DSI와 패널 초기화 패치, 60 Hz 제한, 프레임버퍼 경로와 입력 키 처리 수정. 실기기에서 화면과 터치를 확인했습니다. |
| GPU | GS101 Mali 지원 Mesa 패치와 커널 전력 관리 구성을 반영했습니다. |
| Wi-Fi / Bluetooth | bcmdhd와 BCM4389 펌웨어 로딩, NetworkManager 및 Bluetooth 서비스 순서를 수정했습니다. Wi-Fi 토글 재연결 문제를 거쳐 작동을 확인했습니다. |
| 통신 | CPIF와 Oriole 모뎀 런타임을 Bluejay 슬롯에 맞췄습니다. APN 자동 선택, IMS 등록, SMS 발신 주소와 통화 오디오 경로를 수정했습니다. 실기기에서 LTE, 통화 연결, SMS 수신과 발신 표시를 확인했습니다. 통신사별 재검증이 필요합니다. |
| 오디오 | AoC, CS35L41 및 마이크 라우팅과 통화 중 출력 전환, 볼륨 키와 화면 표시를 수정했습니다. 스피커 보호에는 기기별 보정 파일이 필요합니다. |
| 센서 | AoC 센서와 Plasma 화면 회전, 자동 밝기, 통화 중 근접 감지를 연동했습니다. 기기별 센서 레지스트리는 별도로 준비해야 합니다. |
| 카메라 | IMX355, IMX363, IMX386 전원과 CSI 연결, libcamera 센서 처리 및 튜닝, Plasma Camera 호환 패치를 추가했습니다. 세 카메라 영상은 실기기에서 확인했습니다. IMX386은 중앙 크롭으로 가장자리 왜곡을 줄였습니다. 노출 반영 속도와 색감은 더 조정할 여지가 있습니다. |
| GNSS | BCM47765 제어와 Android GNSS 런타임, GeoClue 연결을 실험했습니다. 원시 측정 콜백과 위치 고정은 아직 확인하지 못했습니다. 기본 설치에서 GNSS 서비스는 활성화하지 않습니다. |
| 재난문자 | KPAS UCS-2 디코딩과 분할 조립, Plasma 알림을 실험적으로 연결했습니다. r21은 inotify로 파일 변경을 기다리며 실패 시 제한적으로 재시도합니다. 실기기 합성 알림을 확인했습니다. 실제 통신망 CBS 수신과 deep 깨움은 미검증입니다. |
| 전력 / 기타 | 열 제어, 충전 용량 정보, 진동, 플래시라이트, USB 역할 전환 관련 코드를 추가했습니다. 깊은 절전과 충전 중 USB 호스트 동작은 추가 검증이 필요합니다. 지문은 보류했습니다. |

(중요) 실제 재난문자 수신은 검증되지 않았습니다. 안전 경보 수단으로 신뢰하거나 daily-driver로 운용하는 것은 권장하지 않습니다.
또한 최근 대한민국 내 시험 부정행위 등과 관련해서 해당 문제점이 악용될 수 있기 때문에, 수험생이거나 자격증 시험 응시 계획이 있는 분들은 설치를 권장하지 않습니다.
 
Use at your own risk!

## 절전 설정

화면 꺼짐 이후 유휴 절전을 위한 기본값을 추가했습니다. 기존 계정은 `bluejay-suspend-policy --apply` 실행 후 다시 로그인하세요. [절전 설정과 확인 방법](docs/bluejay-suspend.md)을 참고하세요.

## 재난문자와 증분 빌드

`bluejay-modem` r21은 알림 감시기의 주기적 폴링을 inotify로 교체합니다.
알림 전송 실패 시 해당 메시지에 한해 제한적으로 재시도합니다. ARM64
합성 테스트와 실기기 시험 알림 표시를 확인했습니다.

모뎀의 CBS 프레임 형식은 아직 검증되지 않았습니다. 기존 CPIF 공용
깨움 IRQ를 사용하며 CBS 전용 깨움은 확인되지 않았습니다. 자세한 제한과
테스트 방법은 [KPAS 문서](docs/bluejay-kpas.md)를 참고하세요.

기존 r335 환경에서는 `bluejay-modem` 패키지만 증분 빌드할 수 있습니다.

```sh
pmbootstrap build --arch aarch64 bluejay-modem
```

새 알림 감시기는 다음 로그인 때 시작됩니다. 실행 중인 세션에 적용하려면
기존 `bluejay-kpas-notify`를 종료한 뒤 다시 실행하세요.

## 기기별 비공개 데이터

기본 화면과 시스템 이미지를 빌드하는 것과 모든 주변 장치가 동작하는 것은 별개입니다. 특히 모뎀, 센서와 스피커 보정은 기기별 파일이 필요합니다.

- 모뎀은 tools/bluejay/prepare-private-modem.py로 본인 이미지의 system-b.img와 vendor-b.img를 준비하고, tools/bluejay/build-private-libprop.sh로 Android용 libprop을 구성합니다. 결과 android 디렉터리와 props.default는 대상의 /usr/lib/oriole-modem에 설치합니다. 이후 bluejay-modem 패키지의 post-install 훅으로 서비스를 활성화합니다.
- 센서는 tools/bluejay/prepare-private-sensors.py로 vendor 이미지에서 레지스트리를 추출해 /var/lib/bluejay-sensors/registry에 배치합니다. 기기별 persist 보정도 필요합니다.
- 스피커 보정 파일은 검증된 형식의 /var/lib/bluejay/speaker.cal이 있을 때만 스피커 경로에 적용됩니다.
- GNSS 관련 준비와 제한은 docs/bluejay-camera-gnss.md 및 tools/bluejay의 GNSS 스크립트를 참고하세요.

비공개 파일은 Git에 추가하지 마세요. 준비 과정과 통신 서비스 활성화는 기기에서 별도로 진행해야 합니다. SSH가 필요한 경우 사용자가 직접 서비스를 활성화해야 합니다.

## 소스와 참고 자료

- [Google Bluejay 장치 트리](https://android.googlesource.com/kernel/devices/google/bluejay/)와 [GS101 장치 트리](https://android.googlesource.com/kernel/devices/google/gs101/)에서 센서 연결, 전원과 모뎀 정보를 참고했습니다.
- [linux-gs101](https://github.com/Rocho-EL-Locho/linux-gs101), [bcmdhd-gs101](https://github.com/Rocho-EL-Locho/bcmdhd-gs101), [cpif-gs101](https://github.com/Rocho-EL-Locho/cpif-gs101)의 커널 및 모듈을 기반으로 합니다.
- [Oriole 오디오](https://github.com/Rocho-EL-Locho/oriole-audio), [Oriole 모뎀](https://github.com/Rocho-EL-Locho/oriole-modem), [GS101 libcamera](https://github.com/Rocho-EL-Locho/libcamera-gs101)를 참고했습니다.
- [참조한 Bluejay 포팅](https://github.com/Rocho-EL-Locho/pixel6-nura-postmarketos-unofficial)과 [Nura Pixel 6a 문서](https://wiki.nura.eco/wiki/Google_Pixel_6a_(google-bluejay))를 참고했습니다.
- 패치와 패키지별 출처는 각 APKBUILD 및 패치 파일에 있습니다. 자세한 실험 기록은 BLUEJAY-PORT-NOTES.md와 docs/bluejay-camera-gnss.md에 있습니다. 이전 단계의 기록에는 현재와 다른 상태가 포함될 수 있습니다.
- 원래 pmaports 안내는 [문서](docs/upstream-pmaports-readme.md)를 참고하세요.

이 브랜치의 새 클론에서 전체 빌드와 플래시를 처음부터 다시 검증하지는 않았습니다. 기존 실기기 확인 결과와 새 설치 절차의 검증 범위는 다를 수 있습니다.
