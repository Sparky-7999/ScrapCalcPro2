[app]
title = ScrapCalc Pro
package.name = scrapcalcpro
package.domain = org.scrapcalc
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
version = 6.0
requirements = python3==3.11.5,kivy,pyjnius,charset-normalizer==3.3.2
orientation = portrait
fullscreen = 0

android.permissions = BLUETOOTH,BLUETOOTH_ADMIN,BLUETOOTH_CONNECT,BLUETOOTH_SCAN,INTERNET
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
