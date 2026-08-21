from telethon import TelegramClient, events, Button
from telethon.errors import SessionPasswordNeededError, PhoneCodeExpiredError, PhoneCodeInvalidError, PasswordHashInvalidError, PhoneNumberInvalidError
from telethon.tl.functions.account import UpdateStatusRequest
from telethon.tl.functions.messages import ReportRequest
from telethon.tl.types import InputReportReasonSpam, InputReportReasonViolence, InputReportReasonChildAbuse, InputReportReasonPornography, InputReportReasonCopyright, InputReportReasonOther
from telethon.sessions import StringSession
import asyncio
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
import time
import re

load_dotenv()

API_ID = int(os.getenv('API_ID', 25712419))
API_HASH = os.getenv('API_HASH', "1610bd93f11bdfcf68a3b22abb7b811a")
TOKEN = os.getenv('TOKEN', "8857590067:AAFC27FrIFa2XJcHPK_dGEgQEk5l-tRF9wc")

bot = TelegramClient('HSO_bot', API_ID, API_HASH).start(bot_token=TOKEN)

user_data = {}
allowed_users = {47230981: None}
OWNER_ID = 47230981
is_reporting = False
report_delay = 8

def is_valid_link(text):
    url_pattern = re.compile(
        r'^(https?://)?'
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'
        r'localhost|'
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
        r'(?::\d+)?'
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return bool(url_pattern.match(text))

async def check_subscription(user_id):
    if user_id == OWNER_ID:
        return True
    if user_id in allowed_users:
        if allowed_users[user_id] is None:
            return True
        if datetime.now() < allowed_users[user_id]:
            return True
        else:
            
            return False
    return False

async def send_message_with_buttons(chat_id, text, buttons=None):
    if buttons:
        markup = bot.build_reply_markup(buttons)
    else:
        markup = None
    await bot.send_message(chat_id, text, buttons=markup, link_preview=False)

@bot.on(events.NewMessage(pattern='/start'))
async def start(event):
    user_id = event.sender_id
    if not await check_subscription(user_id):
        buttons = [
            [Button.url("حساب المطور", "https://t.me/G_m_R6")],
            [Button.url("قناة البوت", "https://t.me/it_gmr")]
        ]
        await send_message_with_buttons(event.chat_id, "عذرًا، يجب عليك تفعيل البوت أولًا، راسل المطور للاشتراك", buttons)
        
        request_buttons = [
            [Button.inline("الموافقة على المستخدم", data=f"allow_user_{user_id}"),
             Button.inline("رفض المستخدم", data=f"reject_user_{user_id}")]
        ]
        await send_message_with_buttons(OWNER_ID, f"طلب جديد من المستخدم: {event.sender.first_name}\nمعرف المستخدم: {user_id}", request_buttons)
        return

    if user_id not in user_data:
        user_data[user_id] = {
            "accounts": [],
            "selected_posts": [],
            "report_type": None,
            "report_reason": None,
            "report_count": 0,
            "reports_per_post": 1,
            "success_reports": 0,
            "failed_reports": 0
        }

    buttons = [
        [Button.inline("اضافة حساب", data="add_account"), 
         Button.inline("حسباتي", data="show_accounts")],
        [Button.inline("حذف حساب", data="delete_account_menu")],
        [Button.inline("مسح معلوماتي", data="clear_info"),
         Button.inline("معلوماتي", data="show_info")],
        [Button.inline("ضبط الإبلاغ", data="report_settings")],
        [Button.inline("ايقاف الإبلاغ", data="stop_report"), 
         Button.inline("بدء الإبلاغ", data="start_reporting")],
        [Button.url("قناة البوت", "https://t.me/r_yy_9")]
    ]
    await send_message_with_buttons(event.chat_id, "مرحبا بك في بوت إبلاغ داخلي", buttons)

@bot.on(events.NewMessage(pattern='/admin'))
async def admin_panel(event):
    if event.sender_id != OWNER_ID:
        await event.respond("انت لست مطور مرخص")
        return

    buttons = [
        [Button.inline("اضافة مشترك", data="add_user"), Button.inline("حذف مشترك", data="remove_user")],
        [Button.inline("عرض المشتركين", data="show_allowed_users")]
    ]
    await send_message_with_buttons(event.chat_id, "اختر الامر الذي تريد فعله", buttons)

@bot.on(events.CallbackQuery())
async def handle_callback_query(event):
    data = event.data.decode()
    user_id = event.sender_id

    if not await check_subscription(user_id):
        await event.answer("انتهت مدة اشتراكك، يرجى التواصل مع المطور", alert=True)
        return

    if data == "add_account":
        await add_account(event)
    elif data == "show_accounts":
        await show_accounts(event)
    elif data == "show_info":
        await show_info(event)
    elif data == "report_settings":
        await report_settings(event)
    elif data == "set_report_type":
        await set_report_type(event)
    elif data == "set_report_count":
        await set_report_count(event)
    elif data == "set_report_links":
        await set_report_links(event)
    elif data == "back_to_main":
        await start(event)
    elif data == "start_reporting":
        await start_reporting(event)
    elif data == "delete_account_menu":
        await delete_account_menu(event)
    elif data == "stop_report":
        await stop_report(event)
    elif data == "clear_info":
        await clear_info(event)
    elif data.startswith("delete_account_"):
        account_id = int(data.split("_")[2])
        await confirm_delete_account(event, account_id)
    elif data.startswith("confirm_delete_"):
        account_id = int(data.split("_")[2])
        await delete_account(event, account_id)
    elif data.startswith("cancel_delete_"):
        await event.edit("تم الإلغاء")
    elif data.startswith("report_"):
        report_type = data.split("_")[1]
        await handle_report(event, report_type)
    elif data.startswith("allow_user_"):
        target_user_id = int(data.split("_")[2])
        await allow_user(event, target_user_id)
    elif data.startswith("reject_user_"):
        target_user_id = int(data.split("_")[2])
        await reject_user(event, target_user_id)
    elif data == "add_user":
        await add_user(event)
    elif data == "remove_user":
        await remove_user(event)
    elif data == "show_allowed_users":
        await show_allowed_users(event)
    elif data == "set_report_reason":
        await set_report_reason(event)
    elif data.startswith("account_details_"):
        account_id = int(data.split("_")[2])
        await show_account_details(event, account_id)
    elif data.startswith("set_subscription_"):
        await set_subscription_duration(event)
    elif data.startswith("set_count_"):
        count = int(data.split("_")[2])
        await confirm_set_count(event, count)

async def add_account(event):
    user_id = event.sender_id
    async with bot.conversation(event.chat_id, timeout=None) as conv:
        await conv.send_message("ارسل رقم الهاتف بهذا الشكل: +964772939927")
        response = await conv.get_response()
        number = response.text
        
        await conv.send_message("ارسل API ID والـ API HASH بهذا الشكل:\nAPI_ID:API_HASH")
        api_response = await conv.get_response()
        try:
            api_id, api_hash = api_response.text.split(":")
            api_id = int(api_id.strip())
            api_hash = api_hash.strip()
        except ValueError:
            await conv.send_message("يجب إدخال البيانات بالشكل الصحيح: API_ID:API_HASH")
            return
            
        try:
            session = StringSession()
            client = TelegramClient(session, api_id, api_hash)
            await client.connect()
            
            await conv.send_message("جاري إرسال رمز التحقق...")
            sent_code = await client.send_code_request(number)
            phone_code_hash = sent_code.phone_code_hash
            
            await conv.send_message("الان ارسل رمز التحقق بهذا الشكل: 1 2 3 4 5")
            code_response = await conv.get_response()
            code = code_response.text.replace(" ", "")
            
            try:
                await client.sign_in(number, code, phone_code_hash=phone_code_hash)
            except SessionPasswordNeededError:
                await conv.send_message("الان يرجى ارسال رمز التحقق خطوتين")
                password_response = await conv.get_response()
                password = password_response.text
                await client.sign_in(password=password)
            
            me = await client.get_me()
            await client(UpdateStatusRequest(offline=False))
            
            if user_id not in user_data:
                user_data[user_id] = {"accounts": []}
                
            user_data[user_id]["accounts"].append({
                "first_name": me.first_name,
                "id": me.id,
                "number": number,
                "client": client,
                "session_string": session.save(),
                "api_id": api_id,
                "api_hash": api_hash
            })
            
            await conv.send_message(f"تمت إضافة الحساب: {me.first_name}\n\nيمكنك استخدام سلسلة الجلسة هذه لتسجيل الدخول لاحقاً:\n\n`{session.save()}`")
            
        except PhoneNumberInvalidError:
            await conv.send_message("يرجى ارسال رقم هاتف صالح")
        except Exception as e:
            await conv.send_message(f"هنالك خطأ: {str(e)}")

async def show_accounts(event):
    user_id = event.sender_id
    if user_id not in user_data or not user_data[user_id]["accounts"]:
        await event.respond("ليس لديك حسابات مضافة للإبلاغ")
    else:
        buttons = []
        for account in user_data[user_id]["accounts"]:
            buttons.append([Button.inline(
                f"{account['first_name']}",
                data=f"account_details_{account['id']}"
            )])
        await send_message_with_buttons(event.chat_id, "الحسابات المضافة:", buttons)

async def show_account_details(event, account_id):
    user_id = event.sender_id
    if user_id not in user_data or not user_data[user_id]["accounts"]:
        await event.respond("الحساب غير موجود.")
        return
    
    account = None
    for acc in user_data[user_id]["accounts"]:
        if acc["id"] == account_id:
            account = acc
            break
    
    if not account:
        await event.respond("الحساب غير موجود.")
        return
    
    message = f"تفاصيل الحساب:\n\n"
    message += f"الاسم: {account['first_name']}\n"
    message += f"الرقم: {account['number']}\n"
    message += f"الجلسة: `{account['session_string']}`\n\n"
    
    await event.edit(message)

async def show_info(event):
    user_id = event.sender_id
    if user_id not in user_data:
        await event.answer("لا توجد معلومات لعرضها!", alert=True)
        return
    
    info = user_data[user_id]
    message = "معلومات التبليغ:\n\n"
    
    if info["report_type"]:
        message += f"نوع البلاغ: {info['report_type']}\n"
    else:
        message += "نوع البلاغ: لم يتم تحديده\n"
        
    if info["report_reason"]:
        message += f"كليشة التبليغ: {info['report_reason']}\n"
    else:
        message += "كليشة التبليغ: لم يتم تحديدها\n"
        
    message += f"عدد البلاغات لكل رابط: {info.get('reports_per_post', 1)}\n"
    message += f"السليب بين البلاغات: {report_delay} ثانية\n"
    message += f"البلاغات الناجحة: {info.get('success_reports', 0)}\n"
    message += f"البلاغات الفاشلة: {info.get('failed_reports', 0)}\n"
    
    if info["selected_posts"]:
        message += f"عدد الروابط المحددة: {len(info['selected_posts'])}\n"
        message += "روابط المنشورات:\n"
        for link in info["selected_posts"]:
            message += f"{link}\n"
    else:
        message += "لم يتم تحديد أي روابط\n"
    
    await event.edit(message, link_preview=False)

async def clear_info(event):
    user_id = event.sender_id
    if user_id in user_data:
        user_data[user_id] = {
            "accounts": user_data[user_id]["accounts"],
            "selected_posts": [],
            "report_type": None,
            "report_reason": None,
            "report_count": 0,
            "reports_per_post": 1,
            "success_reports": 0,
            "failed_reports": 0
        }
        await event.edit("تم مسح جميع معلومات التبليغ بنجاح")
    else:
        await event.edit("لا توجد معلومات لمسحها")

async def report_settings(event):
    buttons = [
        [Button.inline("تعيين نوع البلاغ", data="set_report_type")],
        [Button.inline("تعيين كليشة البلاغ", data="set_report_reason")],
        [Button.inline("تعيين عدد البلاغات", data="set_report_count")],
        [Button.inline("تعيين روابط البلاغ", data="set_report_links")],
        [Button.inline("رجوع", data="back_to_main")]
    ]
    await event.edit("إعدادات التبليغ:", buttons=buttons)

async def set_report_type(event):
    buttons = [
        [Button.inline("إزعاج", data="report_annoyance"), 
         Button.inline("عنف", data="report_violence")],
        [Button.inline("إساءة أطفال", data="report_child_abuse"), 
         Button.inline("إباحي", data="report_pornographic")],
        [Button.inline("حقوق نشر", data="report_copyright"), 
         Button.inline("مخدرات", data="report_drugs")],
        [Button.inline("معلومات شخصية", data="report_personal_info"), 
         Button.inline("إرهاب", data="report_terrorism")],
        [Button.inline("أسلحة", data="report_weapons"), 
         Button.inline("أخرى", data="report_other")],
        [Button.inline("رجوع", data="report_settings")]
    ]
    await event.edit("اختر نوع البلاغ:", buttons=buttons)

async def set_report_reason(event):
    user_id = event.sender_id
    async with bot.conversation(event.chat_id, timeout=None) as conv:
        await conv.send_message("ارسل كليشة التبليغ", link_preview=False)
        response = await conv.get_response()
        user_data[user_id]["report_reason"] = response.text
        await conv.send_message(f"تم تعيين الكليشة: {user_data[user_id]['report_reason']}", link_preview=False)

async def handle_report(event, report_type):
    user_id = event.sender_id
    user_data[user_id]["report_type"] = report_type
    await event.edit(f"تم تحديد نوع البلاغ: {report_type}")

async def set_report_count(event):
    buttons = [
        [Button.inline("10", data="set_count_10"), Button.inline("20", data="set_count_20")],
        [Button.inline("30", data="set_count_30"), Button.inline("50", data="set_count_50")],
        [Button.inline("100", data="set_count_100"), Button.inline("200", data="set_count_200")],
        [Button.inline("رجوع", data="report_settings")]
    ]
    await event.edit("اختر عدد مرات الإبلاغ (الحد الأقصى لكل رابط):", buttons=buttons)

async def confirm_set_count(event, count):
    user_id = event.sender_id
    user_data[user_id]["reports_per_post"] = count
    await event.edit(f"تم تعيين عدد البلاغات لكل رابط: {count}")

async def set_report_links(event):
    user_id = event.sender_id
    async with bot.conversation(event.chat_id, timeout=None) as conv:
        await conv.send_message("ارسل روابط المنشورات واحد تحت الاخر", link_preview=False)
        response = await conv.get_response()
        raw_links = response.text.split('\n')
        valid_links = [link.strip() for link in raw_links if is_valid_link(link.strip())]
        
        if not valid_links:
            await conv.send_message("لم يتم تحديد روابط صالحة، يرجى التأكد من إدخال روابط صحيحة")
            return
        
        user_data[user_id]["selected_posts"] = valid_links
        await conv.send_message(f"تم تحديد {len(valid_links)} منشورات صالحة")

async def start_reporting(event):
    user_id = event.sender_id
    if user_id not in user_data or not user_data[user_id]["accounts"]:
        await event.respond("ليس لديك حسابات مضافة للإبلاغ")
        return

    if not user_data[user_id]["selected_posts"]:
        await event.respond("يجب عليك تحديد منشورات أولاً!")
        return

    if not user_data[user_id]["report_type"] or not user_data[user_id]["report_reason"]:
        await event.respond("يجب عليك تحديد نوع البلاغ وإدخال الكليشة أولاً!")
        return

    count = user_data[user_id].get("reports_per_post", 1)
    total_reports = len(user_data[user_id]["selected_posts"]) * count
    message = await event.respond(f"جار التبليغ (0/{total_reports})\nالبلاغات الناجحة: 0\nالبلاغات الفاشلة: 0")

    global is_reporting
    is_reporting = True
    current_count = 0
    success = 0
    failed = 0

    report_reason = {
        "annoyance": InputReportReasonSpam(),
        "violence": InputReportReasonViolence(),
        "child_abuse": InputReportReasonChildAbuse(),
        "pornographic": InputReportReasonPornography(),
        "copyright": InputReportReasonCopyright(),
        "drugs": InputReportReasonOther(),
        "personal_info": InputReportReasonOther(),
        "terrorism": InputReportReasonOther(),
        "weapons": InputReportReasonOther(),
        "other": InputReportReasonOther()
    }.get(user_data[user_id]["report_type"], InputReportReasonOther())

    for post_link in user_data[user_id]["selected_posts"]:
        if not is_reporting:
            break
            
        await message.edit(f"جار التبليغ على المنشور:\n{post_link}\nالبلاغات الناجحة: {success}\nالبلاغات الفاشلة: {failed}")
        
        for i in range(count):
            if not is_reporting:
                break
                
            current_count += 1
            
            try:
          
                if "t.me/" in post_link:
                    parts = post_link.split("/")
                    if len(parts) >= 4:
                        entity = parts[3]
                        if len(parts) >= 5 and parts[4].isdigit():
                            msg_id = int(parts[4])
                        else:
                            msg_id = None
                    else:
                        entity = None
                        msg_id = None
                else:
                    entity = None
                    msg_id = None
                
                if entity and msg_id:
                    for account in user_data[user_id]["accounts"]:
                        try:
                         
                            await account["client"](ReportRequest(
                                peer=entity,
                                id=[msg_id],
                                reason=report_reason,
                                message=user_data[user_id]["report_reason"]
                            ))
                            success += 1
                            user_data[user_id]["success_reports"] = success
                        except Exception as e:
                            failed += 1
                            user_data[user_id]["failed_reports"] = failed
                            print(f"Error in reporting: {e}")
                
                await message.edit(
                    f"جار التبليغ ({current_count}/{total_reports})\n"
                    f"المنشور الحالي: {post_link}\n"
                    f"البلاغات المتبقية لهذا المنشور: {count - i - 1}\n"
                    f"البلاغات الناجحة: {success}\n"
                    f"البلاغات الفاشلة: {failed}"
                )
                await asyncio.sleep(report_delay)
            except Exception as e:
                failed += 1
                user_data[user_id]["failed_reports"] = failed
                print(f"Error in reporting process: {e}")
                await asyncio.sleep(report_delay)

    if is_reporting:
        await message.edit(f"تم إرسال {current_count} بلاغات بنجاح.\nالبلاغات الناجحة: {success}\nالبلاغات الفاشلة: {failed}")
        is_reporting = False
    else:
        await message.edit(f"تم إيقاف التبليغ بعد {current_count} بلاغات.\nالبلاغات الناجحة: {success}\nالبلاغات الفاشلة: {failed}")

async def stop_report(event):
    global is_reporting
    if not is_reporting:
        await event.respond("لا يوجد عملية تبليغ لي إيقافها")
        return
        
    is_reporting = False
    await event.respond("تم إيقاف عملية التبليغ")

async def delete_account_menu(event):
    user_id = event.sender_id
    if user_id not in user_data or not user_data[user_id]["accounts"]:
        await event.respond("ليس لديك حسابات مضافة للإبلاغ")
    else:
        buttons = []
        for account in user_data[user_id]["accounts"]:
            buttons.append([Button.inline(
                f"حذف {account['first_name']}",
                data=f"delete_account_{account['id']}"
            )])
        await send_message_with_buttons(event.chat_id, "اختر الحساب الذي تريد حذفه:", buttons)

async def confirm_delete_account(event, account_id):
    buttons = [
        [Button.inline("حذف", data=f"confirm_delete_{account_id}")],
        [Button.inline("إلغاء", data=f"cancel_delete_{account_id}")]
    ]
    await event.edit("هل ترغب في حذف هذا الحساب؟", buttons=buttons)

async def delete_account(event, account_id):
    user_id = event.sender_id
    if user_id in user_data:
        for account in user_data[user_id]["accounts"]:
            if account["id"] == account_id:
                await account["client"].disconnect()
                break
        
        user_data[user_id]["accounts"] = [acc for acc in user_data[user_id]["accounts"] if acc["id"] != account_id]
        await event.edit("تم حذف الحساب بنجاح.")
    else:
        await event.edit("الحساب غير موجود.")

async def allow_user(event, target_user_id):
    if event.sender_id != OWNER_ID:
        await event.respond("ليس لديك صلاحية للقيام بهذا الإجراء!")
        return

    if target_user_id not in allowed_users:
        buttons = [
            [Button.inline("يوم", data=f"set_subscription_1_{target_user_id}"), Button.inline("اسبوع", data=f"set_subscription_7_{target_user_id}")],
            [Button.inline("شهر", data=f"set_subscription_30_{target_user_id}"), Button.inline("3 اشهر", data=f"set_subscription_90_{target_user_id}")],
            [Button.inline("6 اشهر", data=f"set_subscription_180_{target_user_id}")],
            [Button.inline("سنة", data=f"set_subscription_365_{target_user_id}")]
        ]
        await event.edit("اختر مدة الاشتراك:", buttons=buttons)
    else:
        await event.respond("المستخدم مسموح له بالفعل.")

async def reject_user(event, target_user_id):
    if event.sender_id != OWNER_ID:
        await event.respond("ليس لديك صلاحية للقيام بهذا الإجراء!")
        return

    await event.edit(f"تم رفض طلب المستخدم {target_user_id}")
    await bot.send_message(target_user_id, "تم رفض طلبك للاشتراك في البوت")

async def set_subscription_duration(event):
    if event.sender_id != OWNER_ID:
        await event.respond("ليس لديك صلاحية للقيام بهذا الإجراء!")
        return

    data = event.data.decode()
    parts = data.split("_")
    days = int(parts[2])
    target_user_id = int(parts[3])

    expiry_date = datetime.now() + timedelta(days=days)
    allowed_users[target_user_id] = expiry_date
    
    duration_text = ""
    if days == 1:
        duration_text = "يوم واحد"
    elif days == 7:
        duration_text = "اسبوع"
    elif days == 30:
        duration_text = "شهر"
    elif days == 90:
        duration_text = "3 اشهر"
    elif days == 180:
        duration_text = "6 اشهر"
    elif days == 365:
        duration_text = "سنة"
    
    await event.edit(f"تم إضافة المستخدم {target_user_id} لمدة {duration_text}")
    await bot.send_message(target_user_id, f"تم تفعيل اشتراكك في البوت لمدة {duration_text}")

async def add_user(event):
    if event.sender_id != OWNER_ID:
        await event.respond("ليس لديك صلاحية للقيام بهذا الإجراء!")
        return

    async with bot.conversation(event.chat_id, timeout=None) as conv:
        await conv.send_message("ارسل معرف المستخدم الذي تريد إضافته:")
        response = await conv.get_response()
        try:
            user_id = int(response.text)
            if user_id not in allowed_users:
                buttons = [
                    [Button.inline("يوم", data=f"set_subscription_1_{user_id}"), Button.inline("اسبوع", data=f"set_subscription_7_{user_id}")],
                    [Button.inline("شهر", data=f"set_subscription_30_{user_id}"), Button.inline("3 اشهر", data=f"set_subscription_90_{user_id}")],
                    [Button.inline("6 اشهر", data=f"set_subscription_180_{user_id}")],
                    [Button.inline("سنة", data=f"set_subscription_365_{user_id}")]
                ]
                await conv.send_message("اختر مدة الاشتراك:", buttons=buttons)
            else:
                await event.respond("المستخدم مسموح له بالفعل")
        except ValueError:
            await event.respond("يرجى إدخال معرف مستخدم صحيح.")

async def remove_user(event):
    if event.sender_id != OWNER_ID:
        await event.respond("ليس لديك صلاحية للقيام بهذا الإجراء!")
        return

    async with bot.conversation(event.chat_id, timeout=None) as conv:
        await conv.send_message("ارسل معرف المستخدم الذي تريد حذفه:")
        response = await conv.get_response()
        try:
            user_id = int(response.text)
            if user_id in allowed_users:
                del allowed_users[user_id]
                await event.respond(f"تم حذف المستخدم: {user_id}")
                await bot.send_message(user_id, "تم إزالة اشتراكك من البوت")
            else:
                await event.respond("المستخدم غير موجود في القائمة")
        except ValueError:
            await event.respond("يرجى إدخال معرف مستخدم صحيح")

async def show_allowed_users(event):
    if not allowed_users:
        await event.respond("لا يوجد مشتركين")
    else:
        message = "المشتركين:\n"
        now = datetime.now()
        to_remove = []
        
        for user_id, expiry in allowed_users.items():
            if expiry is None:
                message += f"{user_id} - اشتراك دائم\n"
            elif now < expiry:
                remaining = expiry - now
                message += f"{user_id} - ينتهي بعد {remaining.days} يوم\n"
            else:
                to_remove.append(user_id)
        
        for user_id in to_remove:
            del allowed_users[user_id]
            await bot.send_message(OWNER_ID, f"تم إزالة المستخدم {user_id} بعد انتهاء مدة اشتراكه")
        
        if not message.strip() or message == "المشتركين:\n":
            await event.respond("لا يوجد مشتركين مفعلين حالياً")
        else:
            await event.respond(message)

print("Bot is running...")
bot.run_until_disconnected()
