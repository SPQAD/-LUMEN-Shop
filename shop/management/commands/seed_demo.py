from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from django.conf import settings
from decimal import Decimal
from shop.models import Category,Product
class Command(BaseCommand):
    help="Insert six independently generated demonstration products without overwriting edits."
    def handle(self,*args,**options):
        entries=[
          ("LM-J01","轻量防风连帽外套","服装",399,30,"jacket","砂岩色轻量连帽外套，适合春秋通勤与轻户外。松紧袖口与拉链设计。"),
          ("LM-B02","城市机能双肩背包","背包",329,26,"backpack","橄榄绿耐磨尼龙背包，多分区收纳，适合通勤、短途旅行。"),
          ("LM-W03","不锈钢便携保温壶","装备",169,45,"bottle","简约不锈钢瓶身，便携提手设计，适合日常饮水。"),
          ("LM-S04","低帮城市徒步鞋","鞋履",459,18,"shoes","深棕色低帮鞋，舒适鞋面与抓地纹理，适合城市漫步。"),
          ("LM-L05","便携营地氛围灯","装备",239,22,"lantern","紧凑提手造型，暖色光源，适合居家、露营氛围布置。"),
          ("LM-C06","经典水洗鸭舌帽","服装",119,42,"cap","浅米色六片帽型，日常休闲搭配，后部松紧可调。"),
        ]
        count=0
        for sku,name,category,price,stock,image,description in entries:
            c,_=Category.objects.get_or_create(name=category)
            if Product.objects.filter(sku=sku).exists():continue
            p=Product(sku=sku,name=name,category=c,price=Decimal(price),stock=stock,description=description,active=True,featured=image in ("jacket","backpack"))
            file=settings.BASE_DIR/"static"/"shop"/"images"/(image+".webp")
            if file.exists():p.image.save(file.name,ContentFile(file.read_bytes()),save=False)
            p.save()
            count+=1
        self.stdout.write(self.style.SUCCESS(f"演示商品新增 {count} 件；已有 SKU 未覆盖。"))
