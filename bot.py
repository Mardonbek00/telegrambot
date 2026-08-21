import logging
import asyncio
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
    InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
)

BOT_TOKEN = "8951115765:AAFZrHq2kCeHo5r3GQA2jkPYbAOv8wG0Ssg"
GROUP_CHAT_ID = -1004375760168  # Haydovchilar guruhi ID-si
ADMIN_ID = 5821724830             # Admin ID-si

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# FSM Holatlari
class TaxiOrder(StatesGroup):
    direction = State()
    phone = State()
    passengers = State()

class DriverRegistration(StatesGroup):
    full_name = State()
    car_model = State()
    car_number = State()
    phone = State()

# --- KLAVIATURALAR ---

# Asosiy menyu
def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚖 Taksi chaqirish")],
            [KeyboardButton(text="🚕 Haydovchi boʻlish")]
        ],
        resize_keyboard=True
    )

# Yoʻnalish tanlash menyusi
def get_direction_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Toshkent ➡️ Qoʻqon"), KeyboardButton(text="Qoʻqon ➡️ Toshkent")],
            [KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )

# Telefon raqam ulashish menyusi
def get_phone_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)],
            [KeyboardButton(text="◀️ Ortga"), KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )

# Odam soni va pochta tugmalari (Max 4 ta va Pochta)
def get_passengers_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="1 kishi"), KeyboardButton(text="2 kishi")],
            [KeyboardButton(text="3 kishi"), KeyboardButton(text="4 kishi (Salon full)")],
            [KeyboardButton(text="📦 Pochta bor")],
            [KeyboardButton(text="◀️ Ortga"), KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )

# Guruh uchun inline tugma
def get_order_inline_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚖 Mijozni oldim", callback_data="take_order")]
        ]
    )

# --- NAVIGATSIYA VA ASOSIY MENYU ---

@dp.message(CommandStart())
@dp.message(F.text == "🏠 Asosiy menyu")
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Assalomu alaykum! Toshkent-Qoʻqon taksi xizmatiga xush kelibsiz.\nKerakli boʻlimni tanlang:",
        reply_markup=get_main_keyboard()
    )

# --- TAKSI CHAQIRISH TIZIMI ---

@dp.message(F.text == "🚖 Taksi chaqirish")
async def start_order(message: types.Message, state: FSMContext):
    await state.set_state(TaxiOrder.direction)
    await message.answer("Yoʻnalishni tanlang:", reply_markup=get_direction_keyboard())

# Yoʻnalish tanlash
@dp.message(TaxiOrder.direction)
async def process_direction(message: types.Message, state: FSMContext):
    if message.text not in ["Toshkent ➡️ Qoʻqon", "Qoʻqon ➡️ Toshkent"]:
        await message.answer("Iltimos, tugmalardan birini tanlang.")
        return
    
    await state.update_data(direction=message.text)
    await state.set_state(TaxiOrder.phone)
    await message.answer("Telefon raqamingizni yuboring:", reply_markup=get_phone_keyboard())

# Telefon raqam va Ortga qaytish
@dp.message(TaxiOrder.phone)
async def process_phone(message: types.Message, state: FSMContext):
    if message.text == "◀️ Ortga":
        await state.set_state(TaxiOrder.direction)
        await message.answer("Yoʻnalishni qayta tanlang:", reply_markup=get_direction_keyboard())
        return

    phone = message.contact.phone_number if message.contact else message.text
    await state.update_data(phone=phone)
    await state.set_state(TaxiOrder.passengers)
    await message.answer("Nechta yoʻlovchi bor yoki pochta boʻlimini tanlang:", reply_markup=get_passengers_keyboard())

# Yoʻlovchilar soni / Pochta tanlash
@dp.message(TaxiOrder.passengers)
async def process_passengers(message: types.Message, state: FSMContext):
    if message.text == "◀️ Ortga":
        await state.set_state(TaxiOrder.phone)
        await message.answer("Telefon raqamingizni qayta kiriting:", reply_markup=get_phone_keyboard())
        return

    allowed_options = ["1 kishi", "2 kishi", "3 kishi", "4 kishi (Salon full)", "📦 Pochta bor"]
    if message.text not in allowed_options:
        await message.answer("Iltimos, pastdagi tugmalardan birini tanlang.")
        return

    user_data = await state.get_data()
    direction = user_data['direction']
    phone = user_data['phone']
    passengers = message.text

    username = f"@{message.from_user.username}" if message.from_user.username else f"[{message.from_user.first_name}](tg://user?id={message.from_user.id})"

    group_message = (
        f"🚖 **YANGI BUYURTMA!**\n\n"
        f"🚩 **Yoʻnalish:** {direction}\n"
        f"📞 **Tel:** `{phone}`\n"
        f"👥 **Buyurtma turi:** {passengers}\n"
        f"👤 **Mijoz:** {username}"
    )

    await message.answer("Rahmat! Buyurtmangiz qabul qilindi. Tez orada haydovchilarimiz siz bilan bogʻlanadi.", reply_markup=get_main_keyboard())

    try:
        await bot.send_message(
            chat_id=GROUP_CHAT_ID,
            text=group_message,
            parse_mode="Markdown",
            reply_markup=get_order_inline_keyboard()
        )
    except Exception as e:
        logging.error(f"Guruhga xabar yuborishda xatolik: {e}")

    await state.clear()

# --- HAYDOVCHI BOʻLISH TIZIMI ---

@dp.message(F.text == "🚕 Haydovchi boʻlish")
async def start_driver_reg(message: types.Message, state: FSMContext):
    await state.set_state(DriverRegistration.full_name)
    await message.answer(
        "Ism va familiyangizni kiriting:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="🏠 Asosiy menyu")]],
            resize_keyboard=True
        )
    )

@dp.message(DriverRegistration.full_name)
async def process_driver_name(message: types.Message, state: FSMContext):
    await state.update_data(full_name=message.text)
    await state.set_state(DriverRegistration.car_model)
    await message.answer("Moshinangiz rusumi va rangini kiriting (Masalan: Gentra qora):")

@dp.message(DriverRegistration.car_model)
async def process_car_model(message: types.Message, state: FSMContext):
    await state.update_data(car_model=message.text)
    await state.set_state(DriverRegistration.car_number)
    await message.answer("Moshina davlat raqamini kiriting (Masalan: 40 A 777 AA):")

@dp.message(DriverRegistration.car_number)
async def process_car_number(message: types.Message, state: FSMContext):
    await state.update_data(car_number=message.text)
    await state.set_state(DriverRegistration.phone)
    await message.answer("Telefon raqamingizni yuboring:", reply_markup=get_phone_keyboard())

@dp.message(DriverRegistration.phone)
async def process_driver_phone(message: types.Message, state: FSMContext):
    if message.text == "◀️ Ortga":
        await state.set_state(DriverRegistration.car_number)
        await message.answer("Moshina davlat raqamini qayta kiriting:")
        return

    phone = message.contact.phone_number if message.contact else message.text
    user_data = await state.get_data()

    admin_message = (
        f"👨‍✈️ **YANGI HAYDOVCHI ARIZASI!**\n\n"
        f"👤 **Ism:** {user_data['full_name']}\n"
        f"🚗 **Moshina:** {user_data['car_model']}\n"
        f"🔢 **Raqam:** `{user_data['car_number']}`\n"
        f"📞 **Tel:** `{phone}`\n"
        f"💬 **Telegram:** @{message.from_user.username or 'Mavjud emas'}"
    )

    await message.answer("Arizangiz qabul qilindi! Admin koʻrib chiqib, siz bilan bogʻlanadi.", reply_markup=get_main_keyboard())

    try:
        await bot.send_message(chat_id=ADMIN_ID, text=admin_message, parse_mode="Markdown")
    except Exception as e:
        logging.error(f"Adminga xabar yuborishda xatolik: {e}")

    await state.clear()

# --- INLINE CALLBACK HANDLERLARI ---

@dp.callback_query(F.data == "take_order")
async def process_take_order(callback: CallbackQuery):
    driver = callback.from_user
    driver_mention = f"@{driver.username}" if driver.username else driver.first_name

    updated_text = f"{callback.message.text}\n\n✅ **Qabul qildi:** {driver_mention}"
    completed_keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"✅ Olingan ({driver.first_name})", callback_data="order_taken")]
        ]
    )

    await callback.message.edit_text(text=updated_text, reply_markup=completed_keyboard)
    await callback.answer("Buyurtma sizga biriktirildi!", show_alert=True)

@dp.callback_query(F.data == "order_taken")
async def process_order_taken(callback: CallbackQuery):
    await callback.answer("Bu buyurtma allaqachon olingan!", show_alert=True)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
