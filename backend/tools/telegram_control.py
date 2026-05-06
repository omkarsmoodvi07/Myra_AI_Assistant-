import os
import sys
import asyncio
import time
import glob
import base64
from io import BytesIO
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, CommandHandler, filters
from telegram.request import HTTPXRequest 

# --- PATH FIXER ---
# Ensures the tool can find the parent directory and voice modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import voice

# --- CONFIGURATION ---
# Use your existing bot token and user ID
TOKEN = "8670003455:AAGOBSOYwrBBPwcIKGV_-EsTEQOkEutMCFI"
AUTHORIZED_USER_ID = 5318629880 

brain_callback = None 

async def stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """The /stop command: Kills the entire Myra process remotely."""
    if update.effective_user.id != AUTHORIZED_USER_ID:
        return

    await update.message.reply_text("🛑 Shutdown sequence initiated. Goodbye, Omkar.")
    print("\n[System]: Remote Shutdown Signal Received via Telegram.")
    
    await asyncio.sleep(1)
    os._exit(0)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles text, images, and documents, and sends generated media back to the user."""
    user_id = update.effective_user.id
    
    if user_id != AUTHORIZED_USER_ID:
        await update.message.reply_text("⛔ Unauthorized.")
        return

    attached_file_path = None
    text = ""

    # ── IF THE USER SENT A PHOTO ──
    # Downloads the photo to a temporary path for the vision module or local AI
    if update.message.photo:
        print("\n📱 [Telegram]: Receiving image file...")
        try:
            photo_file = await update.message.photo[-1].get_file()
            attached_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp_telegram_img.jpg")
            await photo_file.download_to_drive(attached_file_path)
            
            # Use the caption as the command, or a default prompt
            text = update.message.caption if update.message.caption else "Tell me exactly what you see in this image."
            print(f"📱 [Remote Command]: (Image Attached) {text}")
        except Exception as e:
            await update.message.reply_text(f"❌ Failed to download image: {e}")
            return
            
    # ── IF THE USER SENT A DOCUMENT (.js, .py, .txt, etc.) ──
    elif update.message.document:
        print("\n📱 [Telegram]: Receiving document file...")
        try:
            doc_file = await update.message.document.get_file()
            file_name = update.message.document.file_name
            
            # Save it to the backend folder so Myra can read it
            attached_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), file_name)
            await doc_file.download_to_drive(attached_file_path)
            
            # Extract the caption or provide a default instruction
            text = update.message.caption if update.message.caption else f"Please analyze this file: {file_name}"
            print(f"📱 [Remote Command]: (Document Attached: {file_name}) {text}")
        except Exception as e:
            await update.message.reply_text(f"❌ Failed to download document: {e}")
            return

    # ── IF THE USER SENT NORMAL TEXT ──
    elif update.message.text:
        text = update.message.text
        print(f"📱 [Remote Command]: {text}")

    # Process via Central Router (brain_callback is process_user_command from chatbot.py)
    if brain_callback:
        loop = asyncio.get_running_loop()
        
        # Execute the command and capture the response dictionary or string
        response = await loop.run_in_executor(None, brain_callback, text, attached_file_path)
        
        # ── MEDIA HANDLER: SEND GENERATED IMAGE BACK TO PHONE ──
        # If the response is a dictionary with image data, send it as a photo
        if isinstance(response, dict) and "image" in response:
            try:
                # Decode the base64 string provided by the image tools
                image_data = base64.b64decode(response["image"])
                
                # Send the photo with the text reply as the caption
                await update.message.reply_photo(
                    photo=BytesIO(image_data), 
                    caption=f"🤖 {response.get('text', 'Task complete.')}"
                )
                print("📱 [Telegram]: Generated image successfully sent back to user.")
            except Exception as e:
                await update.message.reply_text(f"⚠️ Failed to send generated image: {e}")
        else:
            # Otherwise, send the response as standard text
            await update.message.reply_text(f"🤖 {response}")
                        
    else:
        await update.message.reply_text("⚠️ Brain offline.")

def start_telegram_bot(callback_function):
    """Initializes the Telegram bot application."""
    global brain_callback
    brain_callback = callback_function
    
    t_request = HTTPXRequest(connection_pool_size=8, connect_timeout=30.0, read_timeout=30.0)
    
    try:
        app = ApplicationBuilder().token(TOKEN).request(t_request).build()
        app.add_handler(CommandHandler("stop", stop_command))
        
        # CRITICAL FIX: Added filters.Document.ALL to intercept files
        app.add_handler(MessageHandler((filters.TEXT | filters.PHOTO | filters.Document.ALL) & (~filters.COMMAND), handle_message))
        
        print("\n✅ [System]: Telegram Remote Link ESTABLISHED.")
        app.run_polling(drop_pending_updates=True) 
        
    except Exception as e:
        print(f"\n❌ [Telegram Connect Error]: Could not reach Telegram servers. Details: {e}")

if __name__ == "__main__":
    start_telegram_bot(lambda x, y: f"Remote test successful. Command received: {x}")