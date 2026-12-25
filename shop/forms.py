from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from PIL import Image
from pathlib import Path
from .models import Product

class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label="电子邮箱",required=True,max_length=254)
    first_name = forms.CharField(label="昵称",max_length=60,required=False)
    class Meta(UserCreationForm.Meta):
        model=User
        fields=("username","first_name","email")
    def clean_email(self):
        email=self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("此邮箱已注册，请使用原账户登录。")
        return email

class QuantityForm(forms.Form):
    quantity=forms.IntegerField(min_value=1,max_value=99,label="数量",initial=1)
class CheckoutForm(forms.Form):
    recipient=forms.CharField(label="收货人",max_length=80)
    phone=forms.CharField(label="联系电话",max_length=40)
    address=forms.CharField(label="详细收货地址",max_length=400,widget=forms.Textarea(attrs={"rows":3}))
    email=forms.EmailField(label="发货通知邮箱")
    confirm=forms.BooleanField(label="我确认使用模拟付款，不会发生真实扣款")
class ShipForm(forms.Form):
    tracking=forms.CharField(label="物流单号",max_length=120)
class ProductAdminForm(forms.ModelForm):
    class Meta:
        model=Product
        fields="__all__"
    def clean_image(self):
        f=self.cleaned_data.get("image")
        if not f or not hasattr(f,"content_type"):
            return f
        if f.size>5*1024*1024:
            raise ValidationError("图片大小不得超过 5 MB。")
        ext=Path(f.name).suffix.lower()
        allowed={".jpg":"JPEG",".jpeg":"JPEG",".png":"PNG",".webp":"WEBP"}
        try:
            f.seek(0)
            with Image.open(f) as im:
                if allowed.get(ext)!=im.format or im.width*im.height>25_000_000:
                    raise ValidationError("请选择 JPG、PNG 或 WebP 图片（最大 2500 万像素）。")
                im.verify()
        except (OSError,ValueError,Image.DecompressionBombError):
            raise ValidationError("无法识别该图片。")
        finally:
            f.seek(0)
        return f
