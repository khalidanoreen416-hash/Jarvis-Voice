[app]
title = JARVIS AI
package.name = jarvisai
package.domain = org.jarvis
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0

requirements = hostpython3==3.11.5,python3==3.11.5,kivy==2.3.0,requests,certifi,charset-normalizer,idna,urllib3,pyjnius,android

orientation = portrait
fullscreen = 0
android.permissions = INTERNET,RECORD_AUDIO,QUERY_ALL_PACKAGES
android.api = 33
android.minapi = 24
android.build_tools = 33.0.2
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
