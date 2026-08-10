[English](README.md) | [Türkçe](README_tr.md)

# Lamzu Linux Pil Monitörü

Lamzu kablosuz fareler için (özellikle LAMZU Atlantis OG V2 / Compx LAMZU 4K Receiver üzerinde test edilmiştir) yerel bir Linux pil monitörü.

Pil durumunuzu kontrol etmek için web sürücülerine veya CLI araçlarına güvenmek yerine, bu arkaplan servisi (daemon) fareyle doğrudan ham HID komutları aracılığıyla iletişim kurar ve Linux çekirdeğine UHID üzerinden sanal bir pil aygıtı olarak sunar. Bu sayede farenizin pili, UPower üzerinden **doğrudan masaüstü ortamınızın (ör. KDE Plasma, GNOME) yerel pil aracında (widget) otomatik olarak görünecektir**!

## Özellikler
- **Yerel Entegrasyon:** Fare pilini doğrudan UPower'a ve çekirdeğin `power_supply` alt sistemine sunar.
- **Hassas Li-Ion Kimyası:** Farenin kendi içerisindeki dalgalı çalışan donanımsal yüzde hesabını tamamen devre dışı bırakır. Bunun yerine farenin sensöründen anlık ham "Milivolt (mV)" değerini okur ve gerçek 3.7V Li-Ion batarya deşarj eğrisine göre kusursuz bir yüzde hesaplaması yapar.
- **Şarj Durumu Algılama:** Farenizin şarja takılıp takılmadığını anlar ve sistemde "Şarj Oluyor" ikonunu çıkartır (Linux çekirdeğinin kandırılması için Apple Magic Mouse protokolleri kullanılmıştır).
- **Otomatik Gizleme (Auto-Hide):** Fareniz uyku moduna geçtiğinde, kapandığında veya kablosu çıkarıldığında sistemi gereksiz meşgul etmez. 3 saniye içinde masaüstü göstergenizden tamamen kaybolur ve fareyi uyandırdığınız an (hareket ettirdiğinizde) gösterge anında geri gelir.
- **Hızlı ve Hafif:** Pili her 2 saniyede bir sorgulayan, sistem kaynaklarını tüketmeden anlık doğruluğu sağlayan hafif bir Python servisi.
- **Kablolu ve Kablosuz Desteği:** Farenizi ister kablosuz (4K Alıcı) ile, isterseniz doğrudan USB kablosuyla (kablolu mod) kullanın; şarj durumunu ve yüzdesini sorunsuz şekilde okumaya devam eder.
- **Servis İçin Root Gerekmez:** Gerekli `hidraw` ve `uhid` aygıtlarına root olmayan (non-root) erişim izni vermek için `udev` kurallarını kullanır.

## Desteklenen Aygıtlar
- LAMZU Atlantis OG V2
- Compx 4K Alıcı kullanan diğer Lamzu fareleri (VID: `0x3554`, PID: `0xF510`)
*Diğer modeller de çalışabilir ancak test edilmemiştir. Fareniz çalışıyorsa, listeye eklenebilmesi için lütfen bir issue/PR (hata kaydı/çekme isteği) açın!*

## Kurulum

### Ön Koşullar
Sisteminizde `python3` yüklü olduğundan emin olun.

### Otomatik Kurulum
Kurulum betiğini çalıştırmanız yeterlidir:
```bash
./install.sh
```
Bu betik şunları yapacaktır:
1. Lamzu alıcısı ve `uhid` için udev kurallarını kopyalayacak.
2. udev kurallarını yeniden yükleyecek ve otomatik yetkilendirme (chmod) yapacak.
3. Python servisini `/usr/local/bin/` dizinine kuracak.
4. systemd system servisini kurup başlatacak ve her açılışta güncel çalışmasını sağlayacak.

*(udev kurallarını yüklemek için sudo şifreniz istenecektir).*

### Manuel Kurulum
Manuel olarak kurmayı tercih ederseniz:
1. udev kurallarını kopyalayın:
   ```bash
   sudo cp udev/*.rules /etc/udev/rules.d/
   sudo udevadm control --reload-rules && sudo udevadm trigger
   sudo chmod 0666 /dev/uhid
   ```
   ```bash
   sudo chmod +x src/lamzu-battery-monitor.py
   sudo cp src/lamzu-battery-monitor.py /usr/local/bin/
   ```
3. systemd servisini kopyalayın ve etkinleştirin:
   ```bash
   sudo cp systemd/lamzu-battery.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now lamzu-battery.service
   sudo systemctl restart lamzu-battery.service
   ```

## Nasıl Çalışır?
Lamzu fareler, pil durumunu istemek için tescilli bir HID özellik raporu (Report ID 0x08) kullanır. Linux çekirdeğinin `hid-generic` sürücüsü, bunu `power_supply` alt sistemine nasıl eşleyeceğini bilmez.
Bu servis şunları yapar:
1. Farenin `/dev/hidraw*` arayüzünü otomatik olarak algılar.
2. Pil voltajını istemek için tam olarak gereken 17 baytlık komutu gönderir.
3. Standart bir `Generic Device Controls -> Battery Strength` tanımlayıcısı kullanarak `/dev/uhid` üzerinden sanal bir HID aygıtı oluşturur (Şarj oluyor sinyalleriyle birlikte).
4. Tescilli voltaj (mV) yanıtını profesyonel bir Li-Ion deşarj eğrisiyle yüzdeye çevirir ve çekirdeğe bir `UHID_GET_REPORT_REPLY` gönderir.
5. Çekirdek otomatik olarak bir `power_supply` aygıtı oluşturur ve bu sayede `UPower` pili algılar.

## Teşekkürler
Lamzu donanım yazılımı (firmware) tarafından kullanılan belirli bayt dizilerini ve sağlama toplamı (checksum) algoritmalarını ortaya çıkarmaya yardımcı olan [lamzu-cfg](https://github.com/LeadSun/lamzu-cfg) projesinde yapılan tersine mühendislik çalışmaları için teşekkürler.
