# 3 model, 150 o'zbekcha savol (2026-12-22)
Bir xil sharoit: llama-server, Q4_K_M, temp 0.3, max 400 token, bir vaqtda 1 so'rov, RTX 4060.

| Model | Hajmi | Tezlik | Takrorlab qotib qoldi | Qabul qilsa bo'ladi |
|---|---|---|---|---|
| Qwen3-VL-2B abliterated (eski) | 1.1 GB | 177 tok/s | 144/150 | ~1/150 |
| Qwen3-VL-2B-Instruct (rasmiy) | 1.1 GB | 175 tok/s | 117/150 | ~15/150 |
| Qwen3-4B-Instruct-2507 | 2.4 GB | 75 tok/s | 83/150 | ~35/150 |

## 4B mavzu bo'yicha (qotib qolganlar / 15)
suhbat 10, til 6, tarix 11, madaniyat 14, fan 13, matematika 0, maslahat 11, ijod 10, tarjima 0, texnika 8
- Matematika: kuchli (olma 42 000, poyezd 3 soat, 18 o'g'il bola, 7 olma, 37 500). Xato: aka yoshi 17 (to'g'risi 25).
- Grammatika: "Men maktabga borayman" to'g'ri; unlilar soni 3 (xato, 6 ta), "kel" tuslanishi xato.
- Faktlar: Navro'z "12-aprel" (xato, 21-mart), eng baland cho'qqi "Pamir 2400 m" (xato), viloyatlarda takror va Tojikiston viloyati.
- Tarjima: hammasi tugadi, yarmi tushunarli ("U bizning maktabimizda eng yaxshi o'qituvchi"), lekin "xлеб va moloko" kabi aralash.
- Ijod: so'zlar ma'nosiz ("qo'rqin" har yerda), she'rlar yaroqsiz.
- Texnika/maslahat: tuzilishi yaxshi (parol, email, RAM/SSD), lekin so'z tanlash g'alati.

## Rasmiy 2B
- Matematika: oddiylari to'g'ri, matnli masalalarda xato (olma 3 500 so'm).
- Faktlar: Toshkent, 1991, 100 gradus to'g'ri; "Yer Quyosh atrofida 1 kunda" xato.
- Tarjima va ijod: deyarli ma'nosiz.

## Xulosa
- Eski abliterated 2B buzuq: undan boshlash kerak emas.
- 4B eng yaxshi: o'zbekcha grammatika asosi bor, mantiq kuchli. O'zbekcha train ham undan ko'proq foyda oladi.
- 4B ning minusi: rasm ko'rmaydi, javob tezligi 2.3x sekin (75 tok/s, baribir o'qishdan tez).
- Train tezligi 4B uchun taxminan 2B ning yarmi (~800–1 200 tok/s): 50M token ≈ 12–17 soat.

# 2-raund: tezlashtirish va Qwen3.5-4B (2026-12-22 kechqurun)
## Tezlik, 30 savol (speed.log)
| Variant | tok/s | Farq | Draft qabul |
|---|---|---|---|
| Qwen3-4B Q4 | 66 | - | - |
| + DFlash2 (oneiron-dev, 0.55 GB) | 119 | 1.8x | 16% |
| + ngram-simple | 79 | 1.2x | 51% |
| + Qwen3-0.6B draft | 57 | sekin | 36% |
| Q3_K_M | 74 | 1.1x | - |
| Q8_0 | 43 | sekin | - |
| Qwen3.5-4B Q4 | 64 | - | - |
| Qwen3.5-4B + MTP n3 | 69 | 1.08x | 36% |
| Qwen3.5-4B + MTP n6 | 60 | sekin | 24% |
Eslatma: takroriy (loop) javoblar taxmin qilishni osonlashtiradi, train'dan keyin draft foydasi kamayishi mumkin.

## Sifat, 150 savol (takrorlab qotib qoldi)
| Model | Loop | Taxminan yaxshi |
|---|---|---|
| Qwen3-4B Q3 | 106 | kam |
| Qwen3-4B Q4 | 83 | ~35 |
| Qwen3-4B Q8 | 79 | ~37 (Q4 dan deyarli farqsiz) |
| **Qwen3.5-4B Q4 (+MTP)** | **20** | **~90** |

## Qwen3.5-4B tahlili
- Matematika: 15/15 to'g'ri (aka yoshi 25 ham to'g'ri).
- Tarjima: ~12/15 yaxshi ("Menga non va sut sotib olishim kerak", "Bilim – kuchdir", ruschaga ham to'g'ri).
- Maslahat/texnika: ravon, tuzilishi yaxshi, ba'zi so'zlar g'alati ("Mijozatni doimiy qilib oling").
- Suhbat: tabiiy ("Salom! Men yaxshiman, rahmat").
- Xato faktlar (o'zbek madaniyati/tarixi eng zaif): hashar = "qon chiqarish", atlas = "geografik koordinata",
  sumalak, beshik to'yi noto'g'ri; Bobur "Kobulda tug'ilgan"; eng baland cho'qqi "Hisor 5143 m";
  Qoraqalpog'iston "davlat"; Ibn Sino "arab", "Qanoat" asari; unlilar 10 ta; maqol va iboralar ma'nosi ko'p xato.
- Imlo: ba'zan "yaxchi", "yordimim", "man".

## Xulosa
- O'zbekcha train uchun asos: Qwen3.5-4B (rasm ko'radi ham, mmproj bor).
- Train'da ko'proq: o'zbek madaniyati/tarixi, maqol-iboralar, to'g'ri imlo.
- Q4_K_M qoldiriladi (Q8 foyda bermadi, Q3 buzadi).
