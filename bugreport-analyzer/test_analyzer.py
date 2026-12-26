import contextlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))

from discovery import (  # noqa: E402
    buscar_reporte_por_fecha,
    capturar_bugreport_adb,
    extraer_zip_seguro,
    listar_reportes_por_fecha,
    localizar_archivo_principal,
    parsear_fecha_carpeta,
)
from history import (  # noqa: E402
    SCHEMA_VERSION,
    comparar_reportes,
    construir_metrics_summary,
)
from html_report import _json_para_script, generar_html  # noqa: E402
from main import (  # noqa: E402
    abrir_dumpstate,
    analizar_dumpstate,
    diagnosticar,
    ejecutar,
    main as cli_main,
    resolver_fuente,
)
from dumpstate_parser import sanitizar_texto, total_anr  # noqa: E402


DUMPSTATE_SANO = """========================================================
== dumpstate: 2026-06-15 12:00:00
========================================================

Build: TEST.202601.001
Network: OPERADOR-DEMO
Bootconfig: androidboot.hardware = "qcom"

------ MEMORY INFO (/proc/meminfo) ------
MemTotal:       11350572 kB
MemFree:          206264 kB
MemAvailable:    3061216 kB
Cached:          2961384 kB
SwapTotal:       4194300 kB
SwapFree:         173164 kB
------ 0.002s was the duration of 'MEMORY INFO' ------

------ DUMPSYS CRITICAL (/system/bin/dumpsys) ------
DUMP OF SERVICE CRITICAL cpuinfo:
Load: 1.21 / 1.82 / 2.13
CPU usage from 1000ms to 0ms ago:
  5.6% 2963/system_server: 2.1% user + 3.4% kernel / faults: 10 minor
  3.4% 1945/surfaceflinger: 1.0% user + 2.4% kernel
------ 1.000s was the duration of 'DUMPSYS CRITICAL' ------

------ SYSTEM LOG (logcat -v threadtime -v printable -v uid -d *:v) ------
06-14 08:10:00.000 10361  6461  6521 E AndroidRuntime: FATAL EXCEPTION: DefaultDispatcher-worker-3
06-14 08:10:00.000 10361  6461  6521 E AndroidRuntime: Process: com.example.demoapp, PID: 6461
06-14 08:10:00.000 10361  6461  6521 E AndroidRuntime: java.lang.IllegalStateException: SharedPreferences in credential encrypted storage are not available until after user (id 0) is unlocked
06-14 08:10:00.000 10361  6461  6521 E AndroidRuntime: \tat android.app.ContextImpl.getSharedPreferences(ContextImpl.java:693)
06-14 14:20:00.000  1047  1875  6946 F libc    : Fatal signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x0000001000 in tid 6946 (DemoWorker), pid 1875 (vendor.samsung.)
06-14 14:20:00.500  1047  7007  7007 F DEBUG   : *** *** *** *** *** *** *** *** *** *** *** *** *** *** *** ***
06-14 14:20:00.500  1047  7007  7007 F DEBUG   : Executable: /vendor/bin/hw/vendor.samsung.hardware.camera.provider-service_64
06-14 14:20:00.500  1047  7007  7007 F DEBUG   : pid: 1875, ppid: 1, tid: 6946, name: DemoWorker  >>> /vendor/bin/hw/vendor.samsung.hardware.camera.provider-service_64 <<<
06-14 14:20:00.500  1047  7007  7007 F DEBUG   : signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x0000001000 (read)
06-14 14:20:00.500  1047  7007  7007 F DEBUG   :       #00 pc 000000000006ece8  /apex/com.android.runtime/lib64/bionic/libc.so
06-15 11:00:00.051  1000  2963  3228 E Watchdog: !@Sync: 8595 heap(MB): 182 / 198 FD: 1532 Threads: 602
06-15 11:00:30.065  1000  2963  3228 E Watchdog: !@Sync: 8596 heap(MB): 163 / 198 FD: 1517 Threads: 602
06-15 11:01:00.000 10000  1234  1234 E <script>alert(1)</script>: Error con tag malicioso
------ 1.000s was the duration of 'SYSTEM LOG' ------

------ KERNEL LOG (dmesg) ------
<6>[260772.449846][ T7291] thermal_sys: thermal: cdev
<3>[260773.987470][ T7966] sec_bat_thermal_check: co_c3: 0, tz(NORMAL)
------ 0.010s was the duration of 'KERNEL LOG (dmesg)' ------

------ PSI cpu (/proc/pressure/cpu) ------
some avg10=11.53 avg60=5.85 avg300=5.23 total=22160693527
full avg10=0.00 avg60=0.00 avg300=0.00 total=0
------ 0.001s was the duration of 'PSI cpu' ------

------ PSI memory (/proc/pressure/memory) ------
some avg10=2.64 avg60=0.83 avg300=0.23 total=768714613
full avg10=2.57 avg60=0.81 avg300=0.20 total=613689214
------ 0.001s was the duration of 'PSI memory' ------

------ PSI io (/proc/pressure/io) ------
some avg10=2.86 avg60=0.86 avg300=0.28 total=1500572057
full avg10=1.73 avg60=0.50 avg300=0.13 total=875636977
------ 0.001s was the duration of 'PSI io' ------

------ UFS PART NUMBER (/sys/block/sda/device/model) ------
DEMO256GB
------ 0.001s was the duration of 'UFS PART NUMBER' ------

------ UFS VENDOR (/sys/block/sda/device/vendor) ------
DEMO_VENDOR
------ 0.001s was the duration of 'UFS VENDOR' ------

------ UFS LT (/sys/class/sec/ufs/lt) ------
1
------ 0.001s was the duration of 'UFS LT' ------

------ UFS ERR SUMMARY (/sys/class/scsi_host/host0/SEC_UFS_err_summary) ------
OPERR : 0, UICCMD : 0, UICERR : 0, FATALERR : 0, UTPERR : 0, QUERYERR : 0
MEDIUM : 0, HWERR : 0
------ 0.001s was the duration of 'UFS ERR SUMMARY' ------

------ SYSTEM PROPERTIES (getprop) ------
[ro.product.manufacturer]: [samsung]
[ro.product.model]: [SM-DEMO1]
[ro.soc.model]: [SM8550]
[ro.hardware]: [qcom]
[ro.build.version.release]: [15]
[ro.build.version.sdk]: [35]
[ro.build.version.oneui]: [70000]
[ro.build.display.id]: [TEST.202601.001]
[ro.build.version.security_patch]: [2026-05-05]
[gsm.operator.alpha]: [OPERADOR-DEMO]
[persist.sys.timezone]: [UTC]
[ro.boot.verifiedbootstate]: [green]
[ro.boot.flash.locked]: [1]
[ro.boot.warranty_bit]: [0]
[ro.crypto.state]: [encrypted]
[ro.debuggable]: [0]
[ro.boot.serialno]: [SERIAL_SECRETO_123]
------ 0.001s was the duration of 'SYSTEM PROPERTIES' ------

------ AP RESET INFO EXTEND (/data/system/users/service/data/eRR.p) ------
2026-06-12 20:19:03-0300 |  REBOOT  |       | REASON: userrequested [-] ,mainline_update
2026-06-13 03:43:58-0300 | SHUTDOWN |       | REASON: no power [-]
------ 0.001s was the duration of 'AP RESET INFO EXTEND' ------

------ ANR FILES (ls -lt /data/anr/) ------
total 0
------ 0.001s was the duration of 'ANR FILES' ------

------ FILESYSTEMS & FREE SPACE (df) ------
Filesystem        1K-blocks     Used Available Use% Mounted on
/dev/block/dm-74  232583372 63441780 169010520  28% /data
------ 0.001s was the duration of 'FILESYSTEMS & FREE SPACE' ------

------ UPTIME (uptime) ------
 12:00:12 up 3 days, 04:10,  0 users,  load average: 1.98, 1.22, 1.12
------ 0.001s was the duration of 'UPTIME' ------

------ DROPBOX SYSTEM SERVER CRASHES (/system/bin/dumpsys -T 30000 dropbox -p system_server_crash) ------
Searching for: system_server_crash

(No entries found.)
------ 0.001s was the duration of 'DROPBOX SYSTEM SERVER CRASHES' ------

------ POWER ON INFO (/proc/boot_stat) ------
!@Boot: bootcomplete                                21206        15604          188
------ 0.001s was the duration of 'POWER ON INFO' ------

------ DUMPSYS HIGH (/system/bin/dumpsys) ------
DUMP OF SERVICE HIGH meminfo:
Total PSS by process:
    678,246K: com.instagram.android (pid 22004 / activities)              (  109,450K in swap)
    494,556K: system (pid 2963)                                           (   53,520K in swap)

Total PSS by OOM adjustment:
Total RAM: 11,350,572K (status normal)
 Free RAM: 5,357,398K (3,624,042K cached pss + 1,621,456K cached kernel +   111,900K free)
 Used RAM: 8,453,106K (6,748,194K used pss + 1,704,912K kernel)
 Lost RAM:   258,649K
     ZRAM: 1,376,868K physical used for 4,162,976K in swap (4,194,300K total swap)
--------- 0.050s was the duration of dumpsys HIGH meminfo

------ DUMPSYS NORMAL (/system/bin/dumpsys) ------
DUMP OF SERVICE adb:
  debugging_manager={
    connected_to_adb=false
    adb_wifi={
      enabled=false
    }
  }
--------- 0.010s was the duration of dumpsys adb

DUMP OF SERVICE battery:
  USB powered: true
  status: 2
  health: 2
  level: 65
  voltage: 4014
  temperature: 292
  technology: Li-ion
  current now: 609
  Adaptive Fast Charging Settings: true
  Super Fast Charging Settings: false
  mProtectBatteryMode: 1
  mProtectionThreshold: 80
  battery FirstUseDate: [20240101]
  mSavedBatteryAsoc: [99]
  mSavedBatteryUsage: [12500]
--------- 0.010s was the duration of dumpsys battery

DUMP OF SERVICE batterystats:
Statistics since last charge:
  Estimated battery capacity: 5000 mAh
  Time on battery: 5h 5m 42s 197ms (67.2%) realtime, 4h 9m 51s 720ms (81.7%) uptime
  Time on battery screen off: 1h 33m 33s 874ms (30.6%) realtime
  Discharge: 2949 mAh
  Screen on: 3h 32m 8s 323ms (69.4%) 39x
  Screen off discharge: 191 mAh
  Screen on discharge: 2758 mAh
  Charge time remaining: 43m 18s 0ms
  Connectivity changes: 292
  Mobile active time: 4h 34m 19s 347ms
  Mobile active 5G time: 46m 32s 319ms
  CONNECTIVITY POWER SUMMARY START
  Cellular Statistics:
     Cellular kernel active time: 4h 34m 19s 339ms (89.7%)
     Cellular data received: 1.23GB
     Cellular data sent: 303.58MB
     Cellular Rx signal strength (RSRP):
       very poor (less than -128dBm):  3s 172ms (0.0%)
       poor (-128dBm to -118dBm):  2s 459ms (0.0%)
       moderate (-118dBm to -108dBm):  3m 33s 43ms (1.2%)
       good (-108dBm to -98dBm):  2h 8m 9s 305ms (41.9%)
       great (greater than -98dBm):  2h 53m 54s 218ms (56.9%)
  Wifi Statistics:
     Wifi data received: 0B
     Wifi data sent: 0B
     Wifi states:
       scanning 5h 5m 42s 197ms (100.0%)
  Estimated power use (mAh):
    Capacity: 5000, Rated: 4855, Typical: 5000, Computed drain: 1982, actual drain: 1982
    Global
    screen: 730 apps: 730
    cpu: 863 apps: 863 duration: 6h 39m 3s 436ms
    mobile_radio: 822 apps: 821
      (on battery, screen on)
      screen: 730 apps: 730
  UID u0a473: 884 fg: 498 (1h 35m 44s 848ms) bg: 8.89 (69ms)
  UID u0a308: 287 fg: 80.1 (43m 22s 192ms) fgs: 31.2 (49m 57s 764ms)

  All partial wake locks:
  Wake lock u0a308 AudioMix: 18m 18s 43ms (0 times) max=834423
  Wake lock u0a354 com.whatsapp:sendinactive: 9s 251ms (5 times) max=3006

--------- 0.050s was the duration of dumpsys batterystats

DUMP OF SERVICE diskstats:
Latency: 0ms [512B Data Write]
Recent Disk Write Speed (kB/s) = 20551
File-based Encryption: true
App Size: 32493502464
App Data Size: 12061255952
App Cache Size: 4290445824
Package Names: ["com.spotify.music","com.whatsapp"]
App Sizes: [5000000000,200000000]
App Data Sizes: [1000000000,800000000]
Cache Sizes: [100000000,50000000]
--------- 0.020s was the duration of dumpsys diskstats

DUMP OF SERVICE thermalservice:
Thermal Status: 0
Current temperatures from HAL:
\tTemperature{mValue=40.1, mType=0, mName=AP, mStatus=0}
\tTemperature{mValue=34.4, mType=3, mName=SKIN, mStatus=0}
\tTemperature{mValue=29.7, mType=2, mName=BAT, mStatus=0}
Temperature static thresholds from HAL:
\tTemperatureThreshold{mType=3, mName=SKIN, mHotThrottlingThresholds=[38.0, 40.0, 42.0, 45.0, 47.0, 60.0, 90.0]}
--------- 0.010s was the duration of dumpsys thermalservice

DUMP OF SERVICE wifi:
ScanAlwaysAvailable true
Wi-Fi is disabled
  rec[0]: ssid = "MiRedPrivadaOculta"
--------- 0.010s was the duration of dumpsys wifi

DUMP OF SERVICE telephony.registry:
  Phone Id=0
    mServiceState={mVoiceRegState=0(IN_SERVICE), mDataRegState=0(IN_SERVICE)}
    mOperatorAlphaLong=OPERADOR-DEMO
    mSignalStrength=SignalStrength:{mLte=CellSignalStrengthLte: rssi=-65 rsrp=-97 rsrq=-11}
    mTelephonyDisplayInfo=TelephonyDisplayInfo {network=LTE, overrideNetwork=LTE_CA, isRoaming=false}
    mIsDataEnabled=true
--------- 0.010s was the duration of dumpsys telephony.registry

------ CHECKIN BATTERYSTATS (/system/bin/dumpsys -T 30000 batterystats -c) ------
9,0,i,uid,10473,com.spotify.music
9,0,i,uid,10308,com.google.android.youtube
9,0,i,uid,10354,com.whatsapp
------ 0.010s was the duration of 'CHECKIN BATTERYSTATS' ------

------ CHECKIN PACKAGE (/system/bin/dumpsys -T 30000 package --checkin) ------
pkg,com.whatsapp,10354
pkg,com.google.android.youtube,10308
pkg,com.spotify.music,10473
------ 0.010s was the duration of 'CHECKIN PACKAGE' ------
"""


DUMPSTATE_TIMELINE_Y_PRIVACIDAD = """========================================================
== dumpstate: 2026-11-20 15:00:00
========================================================

Build: TEST.202611.002
Network: OPERADOR-DEMO

------ SYSTEM LOG (logcat -v threadtime -v printable -v uid -d *:v) ------
11-20 14:11:00.100  1000  2000  2000 I ActivityManager: ANR in com.instagram.android (com.instagram.android/.MainActivity)
11-20 14:11:00.101  1000  2000  2000 I ActivityManager: Reason: Input dispatching timed out MAC=AA:BB:CC:DD:EE:FF IMEI=123456789012345
11-20 14:11:10.000  1000  1100  1100 I lowmemorykiller: Kill 'com.spotify.music' (4100), uid 10473, oom_score_adj 900
11-20 14:12:00.000  1000  2963  3296 D BrightnessThermalClamper: Thermal status observer already started
11-20 14:12:05.000  1000  2963  3296 W ThermalManager: Throttling active status=2 serialno=SERIAL_SECRETO_XYZ
11-20 14:13:00.000 10000  5000  5000 E </script><script>alert(9)</script>: fallo con tag
------ 0.500s was the duration of 'SYSTEM LOG' ------

------ KERNEL LOG (dmesg) ------
<6>[10000.000000][ T100] init: running
<3>[13600.000000][ T101] oom-killer invoked for SERIAL_SECRETO_XYZ MAC=11:22:33:44:55:66
------ 0.010s was the duration of 'KERNEL LOG (dmesg)' ------

------ THERMAL DUMP (/proc/sec_pm_log/thermal_log) ------
[10665.000000] Start lmh cpu7 @2937
[10666.000000] Start lmh cpu7 @2995
------ 0.001s was the duration of 'THERMAL DUMP' ------

------ SYSTEM PROPERTIES (getprop) ------
[ro.product.manufacturer]: [samsung]
[ro.product.model]: [SM-DEMO1]
[ro.build.version.release]: [16]
[ro.build.version.oneui]: [80500]
[ro.build.display.id]: [TEST.202611.002]
[ro.build.version.security_patch]: [2026-11-01]
[ro.boot.verifiedbootstate]: [green]
[ro.boot.flash.locked]: [1]
[ro.boot.warranty_bit]: [0]
[ro.crypto.state]: [encrypted]
[ro.boot.serialno]: [SERIAL_SECRETO_XYZ]
------ 0.001s was the duration of 'SYSTEM PROPERTIES' ------

------ DUMPSYS NORMAL (/system/bin/dumpsys) ------
DUMP OF SERVICE battery:
  level: 45
  voltage: 3810
  temperature: 395
  mSavedBatteryAsoc: [96]
  mSavedBatteryUsage: [15000]
--------- 0.010s was the duration of dumpsys battery

DUMP OF SERVICE batterystats:
  Battery History [Format: 2] (5% used):
    11-20 14:00:00.000 RESET:TIME: 2026-11-20-14-00-00-000
    11-20 14:00:00.100 060 c010001a status=discharging temp=310 volt=4120 ap_temp=35.0 skin_temp=32.0
    11-20 14:10:00.000 058 c010001a status=discharging temp=405 volt=3820 ap_temp=48.5 skin_temp=42.1
    11-20 14:15:00.000 055 c010001a status=discharging temp=395 volt=3890 ap_temp=41.0 skin_temp=37.0
Statistics since last charge:
  Estimated battery capacity: 5000 mAh
  Time on battery: 2h 0m 0s 0ms (80.0%) realtime, 1h 0m 0s 0ms (50.0%) uptime
  Time on battery screen off: 1h 0m 0s 0ms (50.0%) realtime, 40m 0s 0ms (66.7%) uptime
  Discharge: 1100 mAh
  Screen on: 1h 0m 0s 0ms (50.0%) 12x
  Estimated power use (mAh):
    Global
    screen: 400 apps: 400
  UID u0a200: 550 fg: 120 (20m 0s 0ms) fgs: 180 (45m 0s 0ms)
--------- 0.020s was the duration of dumpsys batterystats

DUMP OF SERVICE wifi:
  rec[0]: ssid = "SSID_SECRETO_CASA"
--------- 0.010s was the duration of dumpsys wifi

------ CHECKIN BATTERYSTATS (/system/bin/dumpsys -T 30000 batterystats -c) ------
9,0,i,uid,10200,com.instagram.android
------ 0.010s was the duration of 'CHECKIN BATTERYSTATS' ------
"""


class TestBugreportAnalyzer(unittest.TestCase):
    def test_parseo_y_resolucion_uids(self):
        datos = analizar_dumpstate(io.StringIO(DUMPSTATE_SANO))
        self.assertEqual(datos["dispositivo"]["modelo"], "SM-DEMO1")
        self.assertEqual(datos["dispositivo"]["oneui"], "7.0")
        self.assertEqual(datos["dispositivo"]["tiempo_arranque_ms"], 21206)
        self.assertEqual(datos["dispositivo"]["total_paquetes"], 3)

        apps = datos["bateria"]["consumo_apps"]
        self.assertEqual(apps[0]["paquete"], "com.spotify.music")
        self.assertEqual(apps[0]["etiqueta"], "Spotify")
        self.assertEqual(apps[1]["paquete"], "com.google.android.youtube")

        # Wakelock con ':' en el nombre debe parsearse y resolver UID
        wls = datos["bateria"]["wakelocks"]
        self.assertEqual(len(wls), 2)
        self.assertEqual(wls[1]["paquete"], "com.whatsapp")
        self.assertEqual(wls[1]["nombre"], "com.whatsapp:sendinactive")

    def test_filtrado_watchdog_y_crashes_sin_duplicar(self):
        datos = analizar_dumpstate(io.StringIO(DUMPSTATE_SANO))
        est = datos["estabilidad"]

        # Watchdog !@Sync NO debe contar en errores E ni como alerta
        self.assertEqual(est["watchdog_sync_latidos"], 2)
        self.assertEqual(est["logcat_conteo"]["E"], 5)  # 4 de AndroidRuntime + 1 de <script>
        tags = dict(est["top_tags_error"])
        self.assertNotIn("Watchdog", tags)

        # 1 crash Java + 1 crash nativo (sin duplicar F libc con F DEBUG del mismo PID)
        self.assertEqual(len(est["crashes_java"]), 1)
        self.assertEqual(est["crashes_java"][0]["proceso"], "com.example.demoapp")
        self.assertEqual(len(est["crashes_nativos"]), 1)
        self.assertEqual(est["crashes_nativos"][0]["crashed_pid"], 1875)
        self.assertIn("camera.provider", est["crashes_nativos"][0]["ejecutable"])

    def test_lectura_carpeta_y_zip_con_bytes_invalidos(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)

            # Caso 1: carpeta bugreport con bytes inválidos UTF-8
            carpeta = tmp_path / "bugreport-test-1"
            carpeta.mkdir()
            (carpeta / "main_entry.txt").write_text("dumpstate.txt\n", encoding="utf-8")
            (carpeta / "dumpstate.txt").write_bytes(
                DUMPSTATE_SANO.encode("utf-8") + b"\xff\xfe\x00\n"
            )

            fuente_dir = resolver_fuente(str(carpeta))
            with abrir_dumpstate(fuente_dir) as (_, lineas):
                datos_dir = analizar_dumpstate(lineas)
            self.assertEqual(datos_dir["bateria"]["nivel"], 65)

            # Caso 2: archivo ZIP con main_entry.txt
            ruta_zip = tmp_path / "bugreport-test-2.zip"
            with zipfile.ZipFile(ruta_zip, "w") as zf:
                zf.writestr("main_entry.txt", "dumpstate.txt")
                zf.writestr("dumpstate.txt", DUMPSTATE_SANO.encode("utf-8") + b"\x80\x81")

            fuente_zip = resolver_fuente(str(ruta_zip))
            with abrir_dumpstate(fuente_zip) as (_, lineas):
                datos_zip = analizar_dumpstate(lineas)
            self.assertEqual(datos_zip["almacenamiento"]["data_uso_pct"], 28)

    def test_diagnostico_sano_vs_critico(self):
        datos_sano = analizar_dumpstate(io.StringIO(DUMPSTATE_SANO))
        diag_sano = diagnosticar(datos_sano)
        self.assertEqual(diag_sano["nivel_global"], "atencion")  # 2 crashes menores + wifi scan + 4G
        self.assertGreaterEqual(diag_sano["puntuacion"], 75)

        # Simular escenario crítico: batería < 80%, almacenamiento > 90%, reinicio panic
        datos_crit = analizar_dumpstate(io.StringIO(DUMPSTATE_SANO))
        datos_crit["bateria"]["salud_asoc_pct"] = 72
        datos_crit["almacenamiento"]["data_uso_pct"] = 95
        datos_crit["estabilidad"]["reinicios"].append(
            {
                "fecha": "2026-06-15 10:00:00",
                "tipo": "REBOOT",
                "motivo": "kernel panic",
                "categoria": "anormal",
            }
        )
        diag_crit = diagnosticar(datos_crit)
        self.assertEqual(diag_crit["nivel_global"], "critico")
        self.assertLess(diag_crit["puntuacion"], 60)
        severidades = [h["severidad"] for h in diag_crit["hallazgos"]]
        self.assertIn("critico", severidades)

    def test_html_valido_y_escape_xss_y_privacidad(self):
        datos = analizar_dumpstate(io.StringIO(DUMPSTATE_SANO))
        diag = diagnosticar(datos)
        html_out = generar_html(datos, diag)

        self.assertIn("<!DOCTYPE html>", html_out)
        self.assertIn("Batería y consumo", html_out)
        self.assertIn("Seguridad e integridad", html_out)
        # Escapado de XSS
        self.assertNotIn("<script>alert(1)</script>", html_out)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html_out)
        # Privacidad: ni serial ni SSID deben aparecer
        self.assertNotIn("SERIAL_SECRETO_123", html_out)
        self.assertNotIn("MiRedPrivadaOculta", html_out)

    def test_cli_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            carpeta = tmp_path / "bugreport-cli"
            carpeta.mkdir()
            (carpeta / "dumpstate.txt").write_text(DUMPSTATE_SANO, encoding="utf-8")
            salida_html = tmp_path / "salida.html"

            rc = cli_main([str(carpeta), "-o", str(salida_html)])
            self.assertEqual(rc, 0)
            self.assertTrue(salida_html.is_file())
            self.assertIn("SM-DEMO1", salida_html.read_text(encoding="utf-8"))

    def test_descubrimiento_fechas_mixto_y_subcarpetas(self):
        self.assertEqual(parsear_fecha_carpeta("2026-10-01")[1], "2026-10-01")
        self.assertEqual(parsear_fecha_carpeta("18_11_26")[1], "2026-11-18")
        self.assertIsNone(parsear_fecha_carpeta("no-es-fecha"))

        with tempfile.TemporaryDirectory() as tmp:
            rep_dir = Path(tmp) / "report"
            rep_dir.mkdir()

            # 1) YYYY-MM-DD con bugreport-*.txt en raíz y carpeta FS/
            d1 = rep_dir / "2026-10-01"
            (d1 / "FS").mkdir(parents=True)
            (d1 / "bugreport-SM8550-2026-10-01.txt").write_text(DUMPSTATE_SANO, encoding="utf-8")
            (d1 / "version.txt").write_text("1", encoding="utf-8")

            # 2) DD_MM_YY con subcarpeta extraída
            d2 = rep_dir / "18_11_26"
            sub2 = d2 / "bugreport-2026-11-18"
            (sub2 / "FS").mkdir(parents=True)
            (sub2 / "dumpstate.txt").write_text(DUMPSTATE_SANO, encoding="utf-8")

            # 3) YYYY-MM-DD con dumpstate.txt en raíz
            d3 = rep_dir / "2026-11-20"
            (d3 / "lshal-debug").mkdir(parents=True)
            (d3 / "dumpstate.txt").write_text(DUMPSTATE_TIMELINE_Y_PRIVACIDAD, encoding="utf-8")

            reportes = listar_reportes_por_fecha(rep_dir)
            self.assertEqual([r["fecha_iso"] for r in reportes], ["2026-10-01", "2026-11-18", "2026-11-20"])
            self.assertEqual(localizar_archivo_principal(d1).name, "bugreport-SM8550-2026-10-01.txt")
            self.assertEqual(localizar_archivo_principal(d2), (sub2 / "dumpstate.txt").resolve())

            # Buscar por YYYY-MM-DD debe encontrar 18_11_26
            hallado = buscar_reporte_por_fecha(rep_dir, "2026-11-18")
            self.assertEqual(hallado["carpeta_nombre"], "18_11_26")

            # resolver_fuente sin argumento sobre base_script apuntando al tmp padre selecciona el más reciente
            mas_reciente = resolver_fuente(base_script=Path(tmp))
            self.assertEqual(mas_reciente.name, "2026-11-20")

    def test_metricas_streaming_timeline_correlacion_y_privacidad(self):
        datos = analizar_dumpstate(io.StringIO(DUMPSTATE_TIMELINE_Y_PRIVACIDAD))
        bat = datos["bateria"]
        rt = datos["rendimiento_termico"]
        mem = datos["memoria"]
        lt = datos["linea_tiempo"]

        # Deep sleep: 2h realtime - 1h uptime = 50%; screen off: 60m - 40m = 33.3%
        self.assertEqual(bat["deep_sleep_pct"], 50.0)
        self.assertEqual(bat["deep_sleep_screen_off_pct"], 33.3)
        self.assertEqual(rt["temperatura_max_c"], 48.5)
        self.assertEqual(rt["temperatura_max_sensor"], "AP")
        self.assertEqual(rt["eventos_throttling"], 2)  # 1 episodio LMH coalescido + 1 logcat
        self.assertEqual(mem["lmkd_kills"], 1)
        self.assertGreaterEqual(mem["eventos_presion_memoria"], 2)

        # Serie Battery History + eventos correlacionados
        self.assertGreaterEqual(len(lt["series"]), 3)
        tipos_ev = {e["tipo"] for e in lt["eventos"]}
        self.assertIn("pico_termico", tipos_ev)
        self.assertIn("caida_voltaje", tipos_ev)
        self.assertIn("anr", tipos_ev)
        self.assertIn("lmkd_kill", tipos_ev)
        self.assertIn("throttling_lmh", tipos_ev)
        self.assertGreaterEqual(len(lt["correlaciones"]), 1)

        # Privacidad y escape seguro en JSON/HTML
        diag = diagnosticar(datos)
        summary = construir_metrics_summary(datos, diag, fecha_iso="2026-11-20")
        html_out = generar_html(datos, diag)
        todo = json.dumps(summary, ensure_ascii=False) + "\n" + html_out

        for secreto in (
            "SERIAL_SECRETO_XYZ",
            "AA:BB:CC:DD:EE:FF",
            "11:22:33:44:55:66",
            "123456789012345",
            "SSID_SECRETO_CASA",
        ):
            self.assertNotIn(secreto, todo)
        # No debe romper el tag <script> con cierre prematuro
        self.assertNotIn("</script><script>alert(9)</script>", html_out)

    def test_esquema_summary_all_diff_y_regresiones(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rep_dir = root / "report"
            (rep_dir / "2026-10-01").mkdir(parents=True)
            (rep_dir / "2026-11-20" / "sub").mkdir(parents=True)

            (rep_dir / "2026-10-01" / "dumpstate.txt").write_text(DUMPSTATE_SANO, encoding="utf-8")
            (rep_dir / "2026-11-20" / "sub" / "dumpstate.txt").write_text(
                DUMPSTATE_TIMELINE_Y_PRIVACIDAD, encoding="utf-8"
            )

            with mock.patch("main.DIR_SCRIPT", root):
                buf1 = io.StringIO()
                with contextlib.redirect_stdout(buf1):
                    rc1 = cli_main(["--all"])
                self.assertEqual(rc1, 0)
                self.assertIn("2 analizado(s)", buf1.getvalue())

                # Segunda pasada con --all debe omitir ambos
                buf2 = io.StringIO()
                with contextlib.redirect_stdout(buf2):
                    rc2 = cli_main(["--all"])
                self.assertEqual(rc2, 0)
                self.assertIn("0 analizado(s), 2 ya tenían análisis", buf2.getvalue())

                # Verificar metrics_summary.json y evolución automática en el más reciente
                sum_ruta_1 = rep_dir / "2026-10-01" / "metrics_summary.json"
                sum_ruta_2 = rep_dir / "2026-11-20" / "metrics_summary.json"
                html_ruta_2 = rep_dir / "2026-11-20" / "informe_diagnostico.html"
                self.assertTrue(sum_ruta_1.is_file())
                self.assertTrue(sum_ruta_2.is_file())
                self.assertTrue(html_ruta_2.is_file())

                s1 = json.loads(sum_ruta_1.read_text(encoding="utf-8"))
                s2 = json.loads(sum_ruta_2.read_text(encoding="utf-8"))
                self.assertEqual(s2["schema_version"], SCHEMA_VERSION)
                for clave in (
                    "schema_version",
                    "fecha_reporte",
                    "dispositivo",
                    "puntuacion_general",
                    "bateria",
                    "top_procesos",
                    "termico",
                    "memoria_psi",
                    "almacenamiento",
                    "estabilidad",
                ):
                    self.assertIn(clave, s2)

                diff = comparar_reportes(s2, s1)
                self.assertTrue(diff["actualizacion_sistema"]["cambio"])
                self.assertTrue(any("Instagram" in r for r in diff["regresiones"]))

                html_2 = html_ruta_2.read_text(encoding="utf-8")
                self.assertIn("Evolución vs. reporte anterior", html_2)
                self.assertIn("Correlación temporal interactiva", html_2)

                # Ejecutar --diff explícito y --date
                buf_diff = io.StringIO()
                with contextlib.redirect_stdout(buf_diff):
                    rc_diff = cli_main(["--diff", "2026-10-01", "2026-11-20"])
                self.assertEqual(rc_diff, 0)
                out_diff = buf_diff.getvalue()
                self.assertIn("COMPARATIVA HISTÓRICA", out_diff)
                self.assertTrue(any(sim in out_diff for sim in ("▲", "▼", "=")))

                buf_date = io.StringIO()
                with contextlib.redirect_stdout(buf_date):
                    rc_date = cli_main(["--date", "2026-10-01"])
                self.assertEqual(rc_date, 0)
                self.assertIn("2026-06-15", buf_date.getvalue())

    def test_adb_captura_descompresion_y_zip_slip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rep_dir = root / "report"
            rep_dir.mkdir()

            # 1) Sin dispositivo conectado debe lanzar error descriptivo
            fake_empty = subprocess.CompletedProcess(
                args=["adb", "devices"],
                returncode=0,
                stdout="List of devices attached\n\n",
                stderr="",
            )
            with mock.patch("discovery.subprocess.run", return_value=fake_empty):
                with self.assertRaises(RuntimeError):
                    capturar_bugreport_adb(rep_dir, fecha_iso="2026-11-20")

            # 2) Flujo exitoso: crea report/<fecha>/, descomprime y borra el .zip temporal
            def fake_adb_run(cmd, capture_output=True, text=True, check=False):
                if cmd[:2] == ["adb", "devices"]:
                    return subprocess.CompletedProcess(
                        cmd, 0, "List of devices attached\nFAKE123\tdevice\n", ""
                    )
                if cmd[:2] == ["adb", "bugreport"]:
                    ruta_zip = Path(cmd[2])
                    with zipfile.ZipFile(ruta_zip, "w") as zf:
                        zf.writestr("main_entry.txt", "dumpstate.txt")
                        zf.writestr("dumpstate.txt", DUMPSTATE_SANO)
                    return subprocess.CompletedProcess(cmd, 0, "ok", "")
                raise AssertionError(f"Comando inesperado: {cmd}")

            with mock.patch("discovery.subprocess.run", side_effect=fake_adb_run):
                carpeta = capturar_bugreport_adb(rep_dir, fecha_iso="2026-11-20")
            self.assertTrue((carpeta / "dumpstate.txt").is_file())
            self.assertEqual(list(carpeta.glob("*.zip")), [])

            # 3) Protección contra Zip-Slip
            mal_zip = Path(tmp) / "malicioso.zip"
            with zipfile.ZipFile(mal_zip, "w") as zf:
                zf.writestr("../../escape.txt", "evil")
            with self.assertRaises(ValueError):
                extraer_zip_seguro(mal_zip, rep_dir / "zip_test")

    def test_on_battery_vs_not_on_battery_y_reglas_android17(self):
        dump = """========================================================
== dumpstate: 2026-11-20 15:37:00
========================================================

------ DUMPSYS CRITICAL (/system/bin/dumpsys) ------
DUMP OF SERVICE CRITICAL cpuinfo:
Load: 2.00 / 1.50 / 1.00
CPU usage from 1000ms to 0ms ago:
  0.8% 907/kworker/u16:2-memlat_wq: 0% user + 0.8% kernel
  5.2% 2963/system_server: 2.0% user + 3.2% kernel
------ 0.100s was the duration of 'DUMPSYS CRITICAL' ------

------ SYSTEM LOG (logcat -v threadtime -v printable -v uid -d *:v) ------
11-13 08:36:05.000 10361  6461  6521 E AndroidRuntime: FATAL EXCEPTION: main
11-13 08:36:05.000 10361  6461  6521 E AndroidRuntime: Process: com.example.oldcrash, PID: 6461
11-13 08:36:05.000 10361  6461  6521 E AndroidRuntime: java.lang.RuntimeException: boom
11-20 15:14:54.289  lmkd  1048  1048 I lmkd    : Reclaim 'com.example.bg' (26665), uid 10087, oom_score_adj 995, state 19(0) to free 84088kB rss
------ 0.100s was the duration of 'SYSTEM LOG' ------

------ KERNEL LOG (dmesg) ------
<6>[260900.000000][ T100] init: alive
------ 0.010s was the duration of 'KERNEL LOG (dmesg)' ------

------ THERMAL DUMP (/proc/sec_pm_log/thermal_log) ------
[251300.000000] Start lmh cpu7 @2995
[    13.193785] Start lmh cpu2 @3072
[260700.000000] Start lmh cpu7 @3398
------ 0.001s was the duration of 'THERMAL DUMP' ------

------ PSI memory (/proc/pressure/memory) ------
some avg10=1.00 avg60=1.00 avg300=0.50 total=100
full avg10=0.80 avg60=0.80 avg300=0.40 total=80
------ 0.001s was the duration of 'PSI memory' ------

------ DUMPSYS HIGH (/system/bin/dumpsys) ------
DUMP OF SERVICE HIGH meminfo:
Total RAM: 11,350,572K (status critical)
--------- 0.010s was the duration of dumpsys HIGH meminfo

------ DUMPSYS NORMAL (/system/bin/dumpsys) ------
DUMP OF SERVICE batterystats:
  Battery History [Format: 2] (3% used):
    11-20 14:08:49.000 RESET:TIME: 2026-11-20-14-08-49-000
    11-20 14:08:49.100 072 c2500024 status=discharging temp=294 volt=4026 ap_temp=36.2 skin_temp=33.4
    11-20 14:13:53.000 072 c2980024 temp=304 volt=4010 ap_temp=43.7 skin_temp=35.4
Statistics since last charge:
  Estimated battery capacity: 5000 mAh
  Time on battery: 1m 14s 0ms (1.4%) realtime, 1m 14s 0ms (100.0%) uptime
  Discharge: 14.7 mAh
  CONNECTIVITY POWER SUMMARY START
  Cellular Statistics:
     Cellular kernel active time: 1m 14s 0ms (100.0%)
     Cellular data received: 1.15MB
     Cellular data sent: 101.47KB
  Wifi Statistics:
     WiFi Scan time:  0ms (0.0%)
     Wifi data received: 0B
     Wifi data sent: 0B
     Wifi states:
       scanning 1m 14s 0ms (100.0%)
  Estimated power use (mAh):
      Global
      screen: 5.19 apps: 5.19
      mobile_radio: 153 apps: 153
        (on battery, screen on)
        screen: 5.17 apps: 5.17
        mobile_radio: 2.23 apps: 2.23
        (not on battery, screen off/doze)
        mobile_radio: 150 apps: 150
    UID -5: 145 bg: 145
        mobile_radio=145 mobile_radio:bg=145
        (not on battery, screen off/doze) mobile_radio=145 mobile_radio:bg=145
    UID u0a352: 26.4 fg: 7.48 (6m 44s 0ms)
        screen=5.19 cpu=10.9 mobile_radio=6.42
        (on battery, screen on) screen=5.17 cpu=1.47 cpu:bg=1.47 mobile_radio=2.19 mobile_radio:bg=2.19
        (not on battery, screen on) screen=0.0184 cpu=9.43 mobile_radio=4.23
    UID u0a49: 5.22 fg: 0.870 (8m 38s 0ms) fgs: 3.74 (1h 15m 14s 0ms)
        (on battery, screen on) cpu=0.09 cpu:bg=0.09
        (not on battery, screen off/doze) cpu=5.13 cpu:fgs=3.73
--------- 0.020s was the duration of dumpsys batterystats

DUMP OF SERVICE thermalservice:
  Thermal Status: 0
  Cached temperatures:
  \tTemperature{mValue=44.9, mType=0, mName=AP, mStatus=0}
  Current temperatures from HAL:
  \tTemperature{mValue=37.7, mType=0, mName=AP, mStatus=0}
--------- 0.010s was the duration of dumpsys thermalservice

DUMP OF SERVICE wifi:
  ScanAlwaysAvailable false
  Wi-Fi is disabled
--------- 0.010s was the duration of dumpsys wifi
"""
        datos = analizar_dumpstate(io.StringIO(dump))
        diag = diagnosticar(datos)

        # 1) Consumo on-battery separado de not-on-battery (UID -5 con 0 en batería excluido)
        self.assertAlmostEqual(datos["bateria"]["consumo_componentes"]["screen"], 5.17, places=2)
        self.assertAlmostEqual(datos["bateria"]["consumo_componentes"]["mobile_radio"], 2.23, places=2)
        apps = {a["uid"]: a for a in datos["bateria"]["consumo_apps"]}
        self.assertNotIn("-5", apps)
        self.assertAlmostEqual(apps["u0a352"]["mah"], 8.83, places=2)
        self.assertAlmostEqual(apps["u0a49"]["mah"], 0.09, places=2)

        # 2) LMKD Reclaim y RAM status critical
        self.assertEqual(datos["memoria"]["lmkd_kills"], 1)
        self.assertEqual(datos["memoria"]["eventos_presion_memoria"], 1)
        self.assertEqual(diag["secciones"]["memoria"]["estado"], "atencion")

        # 3) THERMAL DUMP ordenado con espacios y sin eventos viejos en timeline
        rt = datos["rendimiento_termico"]
        self.assertEqual(rt["eventos_lmh"], 3)
        self.assertEqual(rt["eventos_throttling"], 3)
        self.assertEqual(rt["temperatura_max_c"], 43.7)  # Cached 44.9 no debe contaminar
        self.assertEqual(rt["top_cpu"][0]["nombre"], "system_server")
        self.assertEqual(rt["top_cpu"][1]["nombre"], "kworker/u16:2-memlat_wq")

        # 4) Conectividad: sin falsos positivos por scan 0% ni sesión corta de 74s
        titulos = [h["titulo"] for h in diag["hallazgos"]]
        self.assertFalse(any("Wi-Fi" in t for t in titulos))
        self.assertFalse(any("datos móviles" in t for t in titulos))
        html_out = generar_html(datos, diag)
        self.assertIn("0.0%", html_out)

        # 5) Ventana reciente anclada a series de Battery History (no estirada al 11-13)
        lt = datos["linea_tiempo"]
        self.assertGreaterEqual(lt["ventana_inicio_epoch"], 1795183729.0 - 1.0)
        lmh_evs = [e for e in lt["eventos"] if e["tipo"] == "throttling_lmh"]
        self.assertEqual(len(lmh_evs), 2)  # [13.19s] fuera de ventana reciente

        # 6) Comparativa histórica en sesión corta no marca falsa regresión de AOD
        datos_prev = analizar_dumpstate(io.StringIO(DUMPSTATE_SANO))
        s_prev = construir_metrics_summary(datos_prev, diagnosticar(datos_prev), fecha_iso="2026-11-18")
        s_curr = construir_metrics_summary(datos, diag, fecha_iso="2026-11-20")
        diff = comparar_reportes(s_curr, s_prev)
        self.assertEqual(diff["apps_drenaje_nuevo"], [])

    def test_decimar_series_preserva_ultimo_punto(self):
        from dumpstate_parser import _decimar_series

        puntos = [
            {"epoch": float(i), "ap_c": 35.0 + (i == 50) * 15.0, "skin_c": 32.0, "bat_c": 30.0, "volt_mv": 4000}
            for i in range(250)
        ]
        res = _decimar_series(puntos, maximo=200)
        self.assertLessEqual(len(res), 200)
        self.assertEqual(res[0]["epoch"], 0.0)
        self.assertEqual(res[-1]["epoch"], 249.0)
        self.assertTrue(any(p["epoch"] == 50.0 for p in res))


class TestAuditoria(unittest.TestCase):
    """Regresiones de la auditoría del 2026-12-26."""

    def _diag(self, texto):
        datos = analizar_dumpstate(io.StringIO(texto))
        return datos, diagnosticar(datos)

    def test_sin_datos_nunca_se_muestra_como_bien(self):
        datos, diag = self._diag("== dumpstate: 2026-06-15 12:00:00\n")
        self.assertEqual({s["estado"] for s in diag["secciones"].values()}, {"sin_datos"})
        self.assertFalse([h for h in diag["hallazgos"] if h["severidad"] == "bien"])
        self.assertEqual(diag["nivel_global"], "atencion")
        self.assertEqual(diag["veredicto"], "Informe incompleto")
        html_out = generar_html(datos, diag)
        for afirmacion in ("Inactivo", "Desbloqueado", "Intacto", "Estándar (100%)"):
            self.assertNotIn(afirmacion, html_out)

    def test_knox_alterado_es_critico(self):
        _, diag = self._diag(
            DUMPSTATE_SANO.replace("[ro.boot.warranty_bit]: [0]", "[ro.boot.warranty_bit]: [1]")
        )
        self.assertEqual(diag["secciones"]["seguridad"]["estado"], "critico")
        self.assertFalse(any("Sistema intacto" in h["titulo"] for h in diag["hallazgos"]))

    def test_linea_cortada_o_no_numerica_no_detiene_el_analisis(self):
        for clave in ("MemTotal", "level", "temperature", "Thermal Status", "Connectivity changes"):
            texto, n = re.subn(rf"(?m)^(\s*){clave}:.*$", rf"\g<1>{clave}: ", DUMPSTATE_SANO)
            self.assertGreaterEqual(n, 1, clave)
            for variante in (texto, texto.replace(f"{clave}: ", f"{clave}: unknown")):
                datos, diag = self._diag(variante)
                generar_html(datos, diag)
                self.assertEqual(datos["dispositivo"]["modelo"], "SM-DEMO1")

    def test_informe_cortado_en_cualquier_punto(self):
        for fin in range(0, len(DUMPSTATE_SANO), 7):
            datos, diag = self._diag(DUMPSTATE_SANO[:fin])
            generar_html(datos, diag)

    def test_apagados_sin_bateria_restan_solo_30_dias(self):
        def diagnostico(*fechas):
            datos = analizar_dumpstate(io.StringIO(DUMPSTATE_SANO))  # informe del 2026-06-15 12:00:00
            datos["estabilidad"]["reinicios"] = [
                {"fecha": f, "tipo": "SHUTDOWN", "motivo": "no power", "categoria": "sin_bateria"} for f in fechas
            ]
            diag = diagnosticar(datos)
            return diag["puntuacion"], any("batería agotada" in h["titulo"] for h in diag["hallazgos"])

        limpio, _ = diagnostico()
        limite, vencido = "2026-05-16 12:00:00-0300", "2026-05-16 11:59:59-0300"
        self.assertEqual(diagnostico(limite, limite), (limpio - 3, True))
        self.assertEqual(diagnostico(vencido, limite), (limpio, False))
        self.assertEqual(diagnostico("sin fecha", limite), (limpio - 3, True))

    def test_reinicios_por_fallo_restan_solo_30_dias(self):
        def informe(fecha):
            datos = analizar_dumpstate(io.StringIO(DUMPSTATE_SANO))  # informe del 2026-06-15 12:00:00
            datos["estabilidad"]["reinicios"] = [
                {"fecha": fecha, "tipo": "REBOOT", "motivo": "kernel panic", "categoria": "anormal"}
            ]
            diag = diagnosticar(datos)
            return diag, generar_html(datos, diag), construir_metrics_summary(datos, diag)

        reciente, html_reciente, _ = informe("2026-05-16 12:00:00-0300")
        antiguo, html_antiguo, resumen = informe("2026-05-16 11:59:59-0300")
        sin_fecha, _, _ = informe("sin fecha")

        self.assertEqual(reciente["secciones"]["estabilidad"]["estado"], "critico")
        self.assertEqual(sin_fecha["puntuacion"], reciente["puntuacion"])
        self.assertEqual(antiguo["puntuacion"], reciente["puntuacion"] + 20)
        self.assertNotEqual(antiguo["nivel_global"], "critico")
        self.assertIn("1 fallos graves", html_reciente)
        self.assertIn("0 fallos graves", html_antiguo)
        # El antiguo se menciona y sigue en el historial
        self.assertIn("El historial guarda 1 más antiguo(s)", html_antiguo)
        self.assertEqual(resumen["estabilidad"]["reinicios_anormales"], 1)

    def test_fin_de_throttling_no_cuenta_como_evento(self):
        log = "------ SYSTEM LOG (logcat) ------\n" + "".join(
            f"11-20 14:{m}:00.000  1000  2000  2000 I BrightnessThermalClamper: New thermal throttling status = {v}\n"
            for m, v in ((10, 1), (20, 0))
        )
        datos, _ = self._diag("== dumpstate: 2026-11-20 15:00:00\n" + log)
        self.assertEqual(datos["rendimiento_termico"]["eventos_throttling"], 1)

    def test_anr_no_se_cuenta_dos_veces(self):
        texto = (
            "------ SYSTEM LOG (logcat) ------\n"
            "11-20 14:10:00.000  1000  2000  2000 E ActivityManager: ANR in com.demo\n"
            "------ ANR FILES (ls -lt /data/anr/) ------\n"
            "total 120\n"
            "-rw-rw---- 1 tombstoned system 121320 2026-11-20 14:10 trace_00\n"
            "ls: /data/anr/x: Permission denied\n"
        )
        datos, diag = self._diag(texto)
        self.assertEqual(total_anr(datos["estabilidad"]), 1)
        self.assertEqual(construir_metrics_summary(datos, diag)["estabilidad"]["anr_total"], 1)

    def test_correo_se_redacta_sin_tocar_paquetes(self):
        self.assertNotIn("ana.perez@", sanitizar_texto("*sync*/gmail-ls/com.google/ana.perez@gmail.com"))
        self.assertEqual(sanitizar_texto("SyncLock@com.android.x"), "SyncLock@com.android.x")

    def test_json_embebido_no_abre_comentario_ni_script(self):
        self.assertNotIn("<", _json_para_script({"t": "<!--<script></script>"}))

    def test_cli_rechaza_archivos_invalidos_y_combinaciones_ambiguas(self):
        with tempfile.TemporaryDirectory() as tmp:
            vacio = Path(tmp) / "vacio.txt"
            vacio.write_text("", encoding="utf-8")
            solo_cabecera = Path(tmp) / "cabecera.txt"
            solo_cabecera.write_text("== dumpstate: 2026-06-15 12:00:00\n", encoding="utf-8")
            zip_malo = Path(tmp) / "malo.zip"
            zip_malo.write_text("no es zip", encoding="utf-8")
            salida = Path(tmp) / "salida.html"
            for ruta in (vacio, solo_cabecera, zip_malo, Path(tmp) / "no-existe"):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(ejecutar([str(ruta), "-o", str(salida)]), 1)
                self.assertTrue(err.getvalue().startswith("Error: "))
            self.assertFalse(salida.exists())
            for args in (["--date", "2026-11-20", str(vacio)], ["--all", "-o", str(salida)]):
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    cli_main(args)

    def test_cache_antigua_diff_invertido_e_informe_danado(self):
        with tempfile.TemporaryDirectory() as tmp:
            rep_dir = Path(tmp) / "report"
            for fecha, texto in (
                ("2026-10-01", DUMPSTATE_SANO),
                ("2026-10-15", "archivo dañado"),
                ("2026-11-20", DUMPSTATE_TIMELINE_Y_PRIVACIDAD),
            ):
                (rep_dir / fecha).mkdir(parents=True)
                (rep_dir / fecha / "dumpstate.txt").write_text(texto, encoding="utf-8")
                (rep_dir / fecha / "informe_diagnostico.html").write_text("viejo", encoding="utf-8")
            resumen = rep_dir / "2026-10-01" / "metrics_summary.json"
            resumen.write_text('{"schema_version": 1, "puntuacion_general": {}}', encoding="utf-8")

            salida = io.StringIO()
            with mock.patch("main.DIR_SCRIPT", Path(tmp)), contextlib.redirect_stdout(salida):
                cli_main(["--all"])
                principal = rep_dir / "2026-11-20" / "informe_diagnostico.html"
                antes = principal.read_text(encoding="utf-8")
                cli_main(["--diff", "2026-11-20", "2026-10-01"])

            # El resumen de una versión anterior se regenera
            self.assertEqual(json.loads(resumen.read_text(encoding="utf-8"))["schema_version"], SCHEMA_VERSION)
            # --all rehace todos los informes de una versión anterior, no solo el primero
            self.assertIn("2 analizado(s)", salida.getvalue())
            # Un informe dañado se avisa y no impide comparar con el anterior válido
            self.assertIn("Aviso: se omite 2026-10-15", salida.getvalue())
            self.assertIn("2026-10-01 → 2026-11-20", antes)
            # --diff siempre va de la fecha antigua a la nueva y no pisa el informe principal
            self.assertIn("COMPARATIVA HISTÓRICA: 2026-10-01 → 2026-11-20", salida.getvalue())
            self.assertEqual(principal.read_text(encoding="utf-8"), antes)
            self.assertTrue((principal.parent / "informe_diagnostico_vs_2026-10-01.html").is_file())

    def test_adb_no_pierde_capturas(self):
        def adb(dispositivos, contenido_zip):
            def run(cmd, **_):
                if cmd[1] == "devices":
                    return subprocess.CompletedProcess(cmd, 0, "List of devices attached\n" + dispositivos, "")
                Path(cmd[2]).write_bytes(contenido_zip)
                return subprocess.CompletedProcess(cmd, 0, "", "")

            return mock.patch("discovery.subprocess.run", side_effect=run)

        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            rep_dir = Path(tmp)
            # Dos teléfonos: pedir que se elija uno
            with mock.patch.dict("os.environ"):
                os.environ.pop("ANDROID_SERIAL", None)
                with adb("A\tdevice\nB\tdevice\n", b""), self.assertRaisesRegex(RuntimeError, "ANDROID_SERIAL"):
                    capturar_bugreport_adb(rep_dir, fecha_iso="2026-11-20")
            # Si falla la extracción, el .zip capturado se conserva
            with adb("A\tdevice\n", b"zip incompleto"), self.assertRaises(zipfile.BadZipFile):
                capturar_bugreport_adb(rep_dir, fecha_iso="2026-11-20")
            self.assertEqual(len(list((rep_dir / "2026-11-20").glob("*.zip"))), 1)
            # Una segunda captura del mismo día no sobrescribe la primera
            previo = rep_dir / "2026-11-21" / "dumpstate.txt"
            previo.parent.mkdir()
            previo.write_text("original", encoding="utf-8")
            with adb("A\tdevice\n", b""), self.assertRaises(FileExistsError):
                capturar_bugreport_adb(rep_dir, fecha_iso="2026-11-21")
            self.assertEqual(previo.read_text(encoding="utf-8"), "original")


if __name__ == "__main__":
    unittest.main()
