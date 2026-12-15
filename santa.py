import asyncio
import io
import os
import textwrap
from datetime import datetime

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message
from PIL import Image, ImageDraw, ImageFont

# 1. ԿԱՐԳԱՎՈՐՈՒՄՆԵՐ
BOT_TOKEN = "9125970205:AAHt5OBfSXsXedVL9VieGkIcifPSzgAonoE"
FONT_PATH = "DejaVuSans.ttf"  # Համոզվիր, որ տառատեսակը կողքին է
SANTA_BG_PATH = "santa_bg.png"  # Եթե ունես պատրաստի ֆոն, դիր այս անունով

# Ըստ ցանկության՝ Gemini API բանալի, որպեսզի Ձմեռ պապը ամեն անգամ տարբեր պատասխան գրի
GEMINI_API_KEY = "AQ.Ab8RN6Kpa5Z_V1GcMYj54Ke12M8v4QUZyj_9DBH4pDa6LQTSvQ"

router = Router()


class LetterForm(StatesGroup):
    waiting_for_name = State()
    waiting_for_letter = State()


def generate_santa_text(child_name: str, child_letter: str) -> str:
    """Գեներացնում է Ձմեռ պապիկի պատասխան նամակի տեքստը։"""
    if GEMINI_API_KEY:
        try:
            from google import genai
            client = genai.Client(api_key=GEMINI_API_KEY)
            prompt = (
                f"Դու Ձմեռ պապիկն ես։ Երեխան, որի անունն է {child_name}, քեզ գրել է այս նամակը.\n"
                f"«{child_letter}»\n\n"
                "Գրիր ջերմ, հեքիաթային, ոգևորող պատասխան նամակ հայերենով (մոտ 90-120 բառ)։ "
                "Անպայման հիշատակիր նրա անունը և նամակում գրված մանրամասները։ "
                "Մի օգտագործիր markdown նշաններ (* կամ #)։"
            )
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            if response.text:
                return response.text.strip()
        except Exception as e:
            print(f"AI սխալ, անցնում ենք ստանդարտ տեքստի: {e}")

    # Պահեստային ջերմ շաբլոն, եթե AI բանալի չկա
    return (
        f"Սիրելի՛ {child_name},\n\n"
        "Հյուսիսային բևեռից քեզ ջերմ ու կախարդական բարևներ եմ ուղարկում։ "
        "Իմ օգնական էլֆերը հենց նոր բերեցին քո նամակը, և ես մեծ ուրախությամբ կարդացի ամեն մի տողը։\n\n"
        f"Շատ հաճելի էր կարդալ քո գրածը՝ «{child_letter[:90]}...»։ "
        "Ես տեսնում եմ, թե որքան բարի, խելացի ու ջանասեր ես եղել այս ամբողջ տարվա ընթացքում։ "
        "Իմ կախարդական գրքում քո անունը գրված է ամենաբարի երեխաների ցուցակում։\n\n"
        "Իմ արհեստանոցում արդեն սկսվել են ամանորյա պատրաստությունները։ "
        "Շարունակիր լսել մեծերին, լավ սովորել ու ժպտալ, իսկ Ամանորի գիշերը անպայման սպասիր հրաշքի։\n\n"
        "Ջերմ գրկախառնություններով՝\n"
        "Քո Ձմեռ պապիկ"
    )


def create_notebook_pdf(child_name: str, reply_text: str) -> bytes:
    """Ստեղծում է տետրակի էջի տեսքով և Ձմեռ պապիկի ֆոնով PDF ֆայլ։"""
    # A4 չափս 150 DPI-ով (թեթև ու շատ պարզ)
    width, height = 1240, 1754

    # 1. Եթե կա պատրաստի ֆոնային նկար, բացում ենք այն, հակառակ դեպքում՝ նկարում ենք տետրակ
    if os.path.exists(SANTA_BG_PATH):
        img = Image.open(SANTA_BG_PATH).convert("RGB").resize((width, height))
    else:
        img = Image.new("RGB", (width, height), "#FFFDF7")  # Տաք թղթի գույն

    draw = ImageDraw.Draw(img)

    # 2. Եթե պատրաստի ֆոն չկա, նկարում ենք տետրակի վանդակներ/գծեր և դեկոր
    if not os.path.exists(SANTA_BG_PATH):
        # Տետրակի հորիզոնական կապույտ գծեր
        for y in range(280, height - 120, 48):
            draw.line([(80, y), (width - 80, y)], fill="#D6E4F0", width=2)

        # Տետրակի կարմիր լուսանցք (ձախից)
        draw.line([(165, 80), (165, height - 80)], fill="#E87A7A", width=3)

        # Արտաքին տոնական շրջանակ
        draw.rectangle([(45, 45), (width - 45, height - 45)], outline="#C0392B", width=6)

        # Ձյան փաթիլներ վերևի աջ անկյունում
        snow_positions = [(1050, 130), (1120, 190), (980, 210), (1100, 280), (1020, 320)]
        for sx, sy in snow_positions:
            draw.line([(sx - 18, sy), (sx + 18, sy)], fill="#85C1E9", width=3)
            draw.line([(sx, sy - 18), (sx, sy + 18)], fill="#85C1E9", width=3)
            draw.line([(sx - 12, sy - 12), (sx + 12, sy + 12)], fill="#85C1E9", width=2)
            draw.line([(sx - 12, sy + 12), (sx + 12, sy - 12)], fill="#85C1E9", width=2)

        # Նկարում ենք Ձմեռ պապիկի գլխարկի էլեմենտ աջ վերևում
        draw.polygon([(980, 170), (1150, 170), (1065, 75)], fill="#C0392B")
        draw.rounded_rectangle([(970, 160), (1160, 188)], radius=12, fill="#FFFFFF", outline="#D5D8DC", width=2)
        draw.ellipse([(1052, 60), (1080, 88)], fill="#FFFFFF", outline="#D5D8DC", width=2)

    # 3. Տառատեսակների բեռնում
    try:
        title_font = ImageFont.truetype(FONT_PATH, 42)
        subtitle_font = ImageFont.truetype(FONT_PATH, 24)
        body_font = ImageFont.truetype(FONT_PATH, 30)
        stamp_font = ImageFont.truetype(FONT_PATH, 22)
    except OSError:
        title_font = ImageFont.load_default()
        subtitle_font = body_font = stamp_font = title_font

    # 4. Վերնագիր
    draw.text((200, 110), "ՆԱՄԱԿ ՀՅՈՒՍԻՍԱՅԻՆ ԲԵՎԵՌԻՑ", fill="#B03A2E", font=title_font)
    today_str = datetime.now().strftime("%d.%m.%Y")
    draw.text((200, 170), f"Հասցեատեր՝ {child_name}  |  Ամսաթիվ՝ {today_str}", fill="#566573", font=subtitle_font)

    # 5. Հիմնական նամակի տեքստը՝ տետրակի գծերի վրա տեղավորված
    y_text = 288
    line_height = 48  # Համապատասխանում է տետրակի գծերի հեռավորությանը

    for paragraph in reply_text.split("\n"):
        if not paragraph.strip():
            y_text += line_height
            continue
        wrapped_lines = textwrap.wrap(paragraph, width=44)
        for line in wrapped_lines:
            if y_text > height - 220:
                break
            draw.text((195, y_text), line, fill="#1B2631", font=body_font)
            y_text += line_height

    # 6. «Հյուսիսային բևեռ» պաշտոնական կնիք ներքևի աջ մասում
    cx, cy, r = 980, height - 210, 95
    draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], outline="#C0392B", width=5)
    draw.ellipse([(cx - r + 10, cy - r + 10), (cx + r - 10, cy + r - 10)], outline="#C0392B", width=2)
    draw.text((cx - 68, cy - 28), "ՀՅՈՒՍԻՍԱՅԻՆ", fill="#C0392B", font=stamp_font)
    draw.text((cx - 42, cy + 4), "ԲԵՎԵՌ", fill="#C0392B", font=stamp_font)

    # 7. Պահպանում ենք հիշողության մեջ որպես PDF
    pdf_buffer = io.BytesIO()
    img.save(pdf_buffer, format="PDF", resolution=150.0)
    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🎅 Բարև՜ փոքրիկ բարեկամ։ Ես Ձմեռ պապիկի օգնականն եմ։\n\n"
        "Ուզո՞ւմ ես նամակ ուղարկել Ձմեռ պապիկին և ստանալ նրա պատասխանը։\n"
        "Նախ գրիր **քո անունը** 👇",
        parse_mode="Markdown",
    )
    await state.set_state(LetterForm.waiting_for_name)


@router.message(LetterForm.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    child_name = (message.text or "").strip()
    if len(child_name) < 2:
        await message.answer("Խնդրում եմ գրիր քո անունը՝ տառերով։")
        return

    await state.update_data(child_name=child_name)
    await message.answer(
        f"Շատ հաճելի է, **{child_name}** 🎄\n\n"
        "Հիմա մեկ հաղորդագրությամբ գրիր քո նամակը Ձմեռ պապիկին՝ "
        "շնորհավորանքներդ, թե ինչ լավ գործեր ես արել այս տարի և ինչ նվեր ես երազում ստանալ ✨",
        parse_mode="Markdown",
    )
    await state.set_state(LetterForm.waiting_for_letter)


@router.message(LetterForm.waiting_for_letter)
async def process_letter(message: Message, state: FSMContext):
    child_letter = (message.text or "").strip()
    if not child_letter:
        await message.answer("Գրիր նամակի տեքստը, որպեսզի ուղարկեմ Ձմեռ պապիկին։")
        return

    data = await state.get_data()
    child_name = data["child_name"]

    wait_msg = await message.reply("❄️ Քո նամակը թռավ Հյուսիսային բևեռ... Ձմեռ պապիկը կարդում է և պատասխան է գրում...")

    # Գեներացնում ենք տեքստն ու PDF-ը առանձին հոսքում, որ բոտը չկախի
    reply_text = await asyncio.to_thread(generate_santa_text, child_name, child_letter)
    pdf_bytes = await asyncio.to_thread(create_notebook_pdf, child_name, reply_text)

    pdf_file = BufferedInputFile(pdf_bytes, filename=f"Dzmer_Papik_{child_name}.pdf")

    await wait_msg.delete()
    # Պատասխանում ենք հենց երեխայի նամակին (reply)
    await message.reply_document(
        document=pdf_file,
        caption=f"🎅 Սիրելի՛ **{child_name}**, Ձմեռ պապիկը կարդաց քո նամակը և հատուկ քեզ համար պատասխան ուղարկեց։ Բացիր PDF-ը և կարդա 🎄✨",
        parse_mode="Markdown",
    )
    await state.clear()


async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    print("Ձմեռ պապիկի բոտը միացված է...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())