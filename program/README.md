# Paydos — Program Formatı

Her meslek için aynı klasör yapısı kullanılır. Soruları **Cursor’da** `.md` dosyalarından düzenleyebilir, **Word’de** `.docx` dosyalarını açabilirsin.

## Klasör yapısı

```
program/
  meslekler/
    <meslek-slug>/          örn. bilgisayar-muhendisligi
      bolum.json            tüm bölüm verisi (tek kaynak)
      00-cekim-kagidi.md    çekim kâğıdı özeti
      01-tanitim.md …       bölüm bölüm sorular
      docx/                 Word dosyaları (script ile üretilir)
  sablon/
    yeni-meslek.json        yeni meslek eklerken kopyala
  scripts/
    build-docx.py           JSON → DOCX
    build-kartlar-html.py   JSON → ön/arka kart HTML
  index.html                tüm meslekler — kartlara giriş
```

## Yeni meslek eklemek

1. `sablon/yeni-meslek.json` dosyasını kopyala → `meslekler/<yeni-slug>/bolum.json`
2. `meslek`, `bolumNo`, `akış` ve `bolumler` alanlarını doldur
3. Her bölüm için `01-....md` dosyalarını oluştur (veya script’i çalıştırınca docx’ten türet)
4. Terminalde:

```bash
.venv/bin/python program/scripts/build-docx.py bilgisayar-muhendisligi
```

(slug yerine yeni mesleğin klasör adını yaz)

5. Kart HTML:

```bash
.venv/bin/python program/scripts/build-kartlar-html.py <meslek-slug>
```

6. Tarayıcıda `program/index.html` aç → mesleğe tıkla → önizle veya baskıya gönder.

## Dosya türleri

| Dosya | Nerede açılır | Ne için |
|-------|----------------|---------|
| `.md` | Cursor / VS Code | Düzenleme, önizleme |
| `.docx` | Word, Pages | Çekimde elde tutma, paylaşma |
| `bolum.json` | Cursor | Tek kaynak — docx ve kartlar buradan üretilir |
| `kartlar.html` | Tarayıcı | Önizleme + baskı (koyu arka, krem ön) |

## Mevcut meslekler

- [Bilgisayar Mühendisliği](meslekler/bilgisayar-muhendisligi/) — Paydos #1 · [Kartlar](meslekler/bilgisayar-muhendisligi/kartlar.html)
