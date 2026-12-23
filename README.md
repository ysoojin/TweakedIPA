# TweakedIPA

GitHub Actions에서 사용자가 제공한 **Decrypted IPA**에 앱용 트윅을 직접 주입합니다. 주입 엔진은 [cyan (pyzule-rw)](https://github.com/asdfzxcvbn/pyzule-rw)입니다.

## 사용 방법 (PC)

1. 이 저장소의 **Actions → Inject IPA → Run workflow**를 엽니다.
2. `ipa_source`에 직접 다운로드 가능한 HTTPS IPA 주소 또는 저장소 안의 IPA 경로를 넣습니다.
3. `tweak_sources`에 DEB/DYLIB의 HTTPS 직접 다운로드 주소 또는 저장소 경로를 넣습니다. 여러 개라면 쉼표로 구분합니다. 의존 트윅도 함께 지정합니다.
4. 선택적으로 `expected_bundle_id`에 앱의 Bundle ID를 넣어 다른 앱을 실수로 처리하는 것을 방지합니다.
5. 사용 및 배포 권한을 확인하고 `authorized` 체크박스를 선택한 뒤 **Run workflow**를 누릅니다.
6. 작업이 성공하면 해당 실행의 **Artifacts → TweakedIPA**를 다운로드하고 ZIP에서 `Tweaked.ipa`를 꺼냅니다.

예시 입력 (실제 파일 경로로 바꾸세요):

| 항목 | 예시 |
| --- | --- |
| ipa_source | inputs/App.ipa |
| tweak_sources | inputs/Tweak.deb, inputs/Dependency.dylib |
| expected_bundle_id | com.example.app |

## 주의

- 본인이 소유하거나 명시적으로 수정 및 배포 권한을 받은 앱과 트윅만 사용하세요.
- 공개 저장소에서는 실행 입력, 로그 및 결과물이 공개될 수 있습니다. 비공개 파일이나 비밀 토큰이 포함된 URL을 입력하지 마세요. 개인 파일 처리는 저장소를 Private으로 전환한 뒤 사용하세요.
- 암호화된 IPA는 지원하지 않습니다. 별도의 복호화 기능은 없습니다.
- 결과 IPA는 일반 Apple 개발자 서명을 별도로 해야 합니다. 주입만으로 설치 가능 여부가 보장되지 않습니다.
- 트윅의 iOS 버전, 아키텍처, 대상 앱 버전 및 의존성에 따라 작동하지 않을 수 있습니다. 시스템 전용 트윅은 지원을 보장하지 않습니다.
- 자동 트윅 검색은 하지 않습니다. 전달된 트윅만 처리합니다.
- 결과물은 1일간 Actions artifact로 저장됩니다. 원본 파일은 수정하지 않습니다.
