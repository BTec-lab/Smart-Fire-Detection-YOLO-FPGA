Başlamadan önce:
Pyhton:
Eğer OpenCV kütüphanesi ve bağlı paketler bilgisayarda yüklü değilse, python için oluşturduğun proje klasörüne konsoldan gidip şu komutu çalıştır. 
py -m pip install opencv-python ultralytics pyserial
Sorunsuz yüklendiğini gördükten sonra aşağıdaki adıma geç.
pyqt6 kütüphanesini kur 

Fpga:
fpga'yı usb üzerinden yanında gelen musb kabloyla bilgisayara bağla.
Ardından aygıt yöneticisinde Usb serial port aygıtını bul ve parantez içindeki COMX yazısını oku. Burada Com1..Com10 gibi sayısal bir rakam olacak. Bu bilgiyi unutma.

konsol da aynı proje klasöründeyken
py final.py 
komutuyla pyhton scriptini çalıştır.
Ekranda sana com bilgisini soracak. Örneğin COM6 olarak girip enter'a bas. Kamerayı başka bir aygıtın kullanmadığından emin ol.
Scriptin çalışması esnasında adım adım ne yaptığını ekrana yazdırdım. Önce yolo kütüphanesini yüklüyor. Bu biraz zaman alabilir.
Ardından kamerayı başlatacak ve önüne bir kamera görüntü arayüzü gelecek. Kameraya telefondan bir yangın görüntüsü gösterdiğinde, ekranda bu sinyali algıladığını loglayacak ve aynı zamanda bilgiyi com portu üzerinden fpga ya iletecek.