from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django import forms
from . import models

class SignUpForm(UserCreationForm):
    email = forms.EmailField(label="", widget=forms.TextInput(attrs={'class':'form-control', 'placeholder':'Email cím'}))
    first_name = forms.CharField(label="", max_length=50, widget=forms.TextInput(attrs={'class':'form-control', 'placeholder':'Keresztnév'}))
    last_name = forms.CharField(label="", max_length=50, widget=forms.TextInput(attrs={'class':'form-control', 'placeholder':'Vezetéknév'}))

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super(SignUpForm, self).__init__(*args, **kwargs)

        self.fields['username'].widget.attrs['class'] = 'form-control'
        self.fields['username'].widget.attrs['placeholder'] = 'Felhasználónév'
        self.fields['username'].label = ''
        self.fields['username'].help_text = '<span class="form-text text-muted"><small> Kötelező. Legfeljebb 150 karakter. Csak betűk, számok és @/./+/-/_ karakterek.</small></span>'
        
        self.fields['password1'].widget.attrs['class'] = 'form-control'
        self.fields['password1'].widget.attrs['placeholder'] = 'Jelszó'
        self.fields['password1'].label = ''
        self.fields['password1'].help_text = '<ul class="form-text text-muted"><li><small>A jelszó nem hasonlíthat túlságosan a személyes adataidra.</small></li><li><small>A jelszónak legalább 8 karakter hosszúnak kell lennie.</small></li><li><small>A jelszó nem lehet gyakran használt jelszó.</small></li><li><small>A jelszó nem állhat csak számokból.</small></li></ul>'
        
        self.fields['password2'].widget.attrs['class'] = 'form-control'
        self.fields['password2'].widget.attrs['placeholder'] = 'Jelszó megerősítése'
        self.fields['password2'].label = ''
        self.fields['password2'].help_text = '<span class="form-text text-muted"><small>Add meg ugyanazt a jelszót a megerősítéshez.</small></span>'


class AddRecordForm(forms.ModelForm):
    product = forms.CharField(required=True, label="", widget=forms.TextInput(attrs={'class':'form-control', 'placeholder':'Termék neve'}))
    value = forms.IntegerField(required=True, label="", widget=forms.NumberInput(attrs={'class':'form-control', 'placeholder':'Érték'}))
    unit = forms.CharField(required=True, label="", widget=forms.TextInput(attrs={'class':'form-control', 'placeholder':'Egység'}))
    class Meta:
        model = models.Parent
        fields = ['name1', 'name2', 'email', 'phone_number']
        