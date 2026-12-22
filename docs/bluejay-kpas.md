# Bluejay 재난방송(KPAS) 분석 도구

`bluejay-kpas-decode`는 3GPP TS 23.041의 GSM 형식 CBS 페이지에서
한국 KPAS 식별자를 확인하고 UCS-2 본문을 복원합니다. 입력은 모뎀 헤더를
제외한 88바이트 페이지의 16진수입니다. 여러 페이지는 인자로 각각 전달하거나
표준 입력에 한 줄씩 넣습니다. 순서는 상관없으며 누락·충돌은 오류로 처리합니다.

이 도구는 일반 SMS를 변경하지 않습니다. 모뎀의 미처리 SIT indication 중 8바이트 헤더 뒤에 정확히 88바이트
GSM CBS 페이지가 있는 경우만 실험적으로 수신합니다. 페이지를 모아
`/run/bluejay-kpas`에 기록하고 Plasma 세션의 `bluejay-kpas-notify`가
데스크톱 알림을 표시합니다. 일반 SMS 경로는 변경하지 않습니다.

실제 Bluejay 모뎀의 CBS 이벤트 번호와 프레임 형식은 아직 확인되지
않았습니다. 따라서 이 연결 방식은 가설이며 실제 재난경보 수신은
보장되지 않습니다. LTE/UMTS 형식, 다른 인코딩, 절전 중 깨움과 경보음은
지원이 확인되지 않았습니다. 공식 시험 방송이나 검증된 수신 기록으로
확인하기 전에는 안전 경보 수단으로 의존하지 마세요.

설치 후 다음 로그인부터 알림 감시기가 자동 시작됩니다. 현재 세션에서는
`bluejay-kpas-notify`를 실행할 수 있습니다.
모뎀이 UMTS/LTE 형식이나 다른 인코딩을 전달하면 별도 변환이 필요합니다.

참고 자료는 [3GPP TS 23.041](https://www.etsi.org/deliver/etsi_ts/123000_123099/123041/18.08.00_60/ts_123041v180800p.pdf)과
[3GPP TS 23.038](https://www.etsi.org/deliver/etsi_ts/123000_123099/123038/)입니다.

개발 테스트는 저장소 루트에서 다음과 같이 실행합니다.

    python3 -m unittest discover -s tools/bluejay/tests -p 'test_kpas.py'
