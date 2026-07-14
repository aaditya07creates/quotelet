from moviepy.editor import *
import random
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import os
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials

description = "#ShortVideo #InspirationalVideo #MotivationalVideo #QuoteVideo #Quotelet #MotivationalQuotes #InspirationalQuotes #DailyQuotes #QuoteOfTheDay #WordsOfWisdom #PositiveVibes #LifeQuotes #SuccessQuotes"

# Wrap text function to fit within the specified width
def wrap_text(text, font, max_width):
    lines = []
    words = text.split()
    current_line = ""

    for word in words:
        test_line = f"{current_line} {word}".strip()
        text_bbox = font.getbbox(test_line)
        text_width = text_bbox[2] - text_bbox[0]  # Calculate width from bbox
        if text_width <= max_width:
            current_line = test_line
        else:
            if current_line:  # Avoid appending empty lines
                lines.append(current_line)
            current_line = word

    if current_line:  # Append any remaining text
        lines.append(current_line)
    return "\n".join(lines)


# Create a text clip with a quote, author, AI text, and watermark
def create_text_clip(text, author, quote_fontsize=60, author_fontsize=40, ai_text_fontsize=30, color='white', size=(1280, 720), padding=100, duration=30):
    img = Image.new("RGBA", size, (30, 30, 30, 180))  # Dark gray background
    draw = ImageDraw.Draw(img)

    # Load fonts for text
    quote_font = ImageFont.truetype("arial.ttf", quote_fontsize)
    author_font = ImageFont.truetype("arial.ttf", author_fontsize)
    ai_text_font = ImageFont.truetype("arial.ttf", ai_text_fontsize)

    # Calculate drawing area
    drawing_area_width = size[0] - 2 * padding
    drawing_area_height = size[1] - 2 * padding

    # Wrap the quote text to fit
    wrapped_text = wrap_text(text, quote_font, drawing_area_width)
    author_text = f"~ {author}"
    ai_text = "An automated A.I. channel"

    # Draw the text onto the image
    quote_bbox = draw.textbbox((0, 0), wrapped_text, font=quote_font)
    text_width, text_height = quote_bbox[2] - quote_bbox[0], quote_bbox[3] - quote_bbox[1]

    text_x = padding
    text_y = max((drawing_area_height - text_height) / 2 + padding, padding)
    draw.text((text_x, text_y), wrapped_text, font=quote_font, fill=color)

    author_y = text_y + text_height + 20
    draw.text((text_x, author_y), author_text, font=author_font, fill=color)

    ai_bbox = draw.textbbox((0, 0), ai_text, font=ai_text_font)
    ai_text_x = (size[0] - (ai_bbox[2] - ai_bbox[0])) / 2
    ai_text_y = author_y + author_fontsize + 80
    draw.text((ai_text_x, ai_text_y), ai_text, font=ai_text_font, fill=color)

    # Add watermark
    watermark_text = "Quotelet"
    watermark_fontsize = 30
    watermark_font = ImageFont.truetype("arial.ttf", watermark_fontsize)
    watermark_x = padding
    watermark_y = size[1] - padding - watermark_fontsize
    draw.text((watermark_x, watermark_y), watermark_text, font=watermark_font, fill=color)

    # Convert to NumPy array for video processing
    img_np = np.array(img)
    img_clip = ImageClip(img_np).set_duration(duration).set_position('center')
    return img_clip

def create_short_video(automatedvidgen_path):
    quotes_file = "C:/Users/aadit/Downloads/automatedvidgen/quotes.txt"
    video_folder = "C:/Users/aadit/Downloads/automatedvidgen/videos"
    audio_folder = "C:/Users/aadit/Downloads/automatedvidgen/audios"
    finished_videos_folder = "C:/Users/aadit/Downloads/automatedvidgen/finishedvideos"

    with open(quotes_file, 'r', encoding='utf-8') as f:
        quotes = f.readlines()

    # Get a list of available quotes and their original indexes
    available_quotes = [(index, quote) for index, quote in enumerate(quotes) if '", "n"' in quote]
    if not available_quotes:
        print("No available quotes left to use.")
        return None

    # Randomly select a quote from the available quotes
    selected_quote_index, selected_quote = random.choice(available_quotes)

    parts = selected_quote.split('", "')
    if len(parts) == 3:
        quote_text = parts[0][1:]
        author = parts[1]
    else:
        print(f'Skipping line due to incorrect format: {selected_quote}')
        return None

    video_files = [f for f in os.listdir(video_folder) if f.endswith(('.mp4', '.mov'))]
    if not video_files:
        print("No video files found.")
        return None

    selected_video = random.choice(video_files)
    video_path = os.path.join(video_folder, selected_video)
    video = VideoFileClip(video_path).without_audio()  # Remove the video's audio

    # Create text overlay for the video
    txt_clip = create_text_clip(quote_text, author, quote_fontsize=70, author_fontsize=40, color='white', size=video.size)

    # Select random audio file
    audio_files = [f for f in os.listdir(audio_folder) if f.endswith(('.mp3', '.wav'))]
    if not audio_files:
        print("No audio files found.")
        return None

    selected_audio = random.choice(audio_files)
    audio_path = os.path.join(audio_folder, selected_audio)
    audio_clip = AudioFileClip(audio_path)

    # Loop the video to match the audio duration if necessary
    if video.duration < audio_clip.duration:
        video = video.loop(duration=audio_clip.duration)

    # Create video with overlay
    video_with_overlay = CompositeVideoClip([video, txt_clip]).set_audio(audio_clip)

    # Trim or extend the video to match the audio length
    final_video = video_with_overlay.subclip(0, audio_clip.duration)

    # Save the final video
    output_file = generate_output_file_name(finished_videos_folder, "short_video", ".mp4")
    final_video.write_videofile(output_file, fps=60, codec='libx264', threads=16)

    return output_file, selected_quote_index


# Generate a unique output file name
def generate_output_file_name(folder, base_name, extension):
    for i in range(1, 1001):
        file_name = f"{base_name}_{i}{extension}"
        file_path = os.path.join(folder, file_name)
        if not os.path.exists(file_path):
            return file_path
    raise FileExistsError("All file names are taken.")

# Update the status of the quote to "used"
def update_quote_status(quotes_file, selected_quote_index, quotes):
    selected_quote = quotes[selected_quote_index].strip()
    if '", "n"' in selected_quote:
        updated_quote = selected_quote.replace('", "n"', '", "y"')
        quotes[selected_quote_index] = updated_quote + "\n"
        with open(quotes_file, 'w', encoding='utf-8') as f:
            f.writelines(quotes)

# Upload video to YouTube
def upload_video_to_youtube(video_path, credentials_path):
    credentials = Credentials.from_authorized_user_file(credentials_path, [
        "https://www.googleapis.com/auth/youtube.upload"
    ])

    youtube = build('youtube', 'v3', credentials=credentials)

    title = os.path.basename(video_path).split('.')[0]
    body = {
        'snippet': {
            'title': title,
            'description': description
        },
        'status': {
            'privacyStatus': 'public',
            'madeForKids': False  # Automatically set to "Not Made for Kids"
        }
    }

    media = MediaFileUpload(video_path, mimetype='video/mp4', resumable=True)

    request = youtube.videos().insert(part=','.join(body.keys()), body=body, media_body=media)

    response = request.execute()
    print(f"Video uploaded successfully: {response['id']}")


# Main program to generate and upload videos
automatedvidgen_path = "C:\\Users\\aadit\\Downloads\\automatedvidgen"
credentials_path = "C:\\Users\\aadit\\QUOTELETTOKEN.json"
quotes_file = "C:\\Users\\aadit\\Downloads\\automatedvidgen\\quotes.txt"


try:
    if not os.path.exists(quotes_file):
        print(f"Quotes file not found at: {quotes_file}")
        input("Press Enter to exit...")
        exit()

    while True:
        try:
            num_videos = int(input("How many videos would you like to generate and upload? "))
            if num_videos > 0:
                break
            else:
                print("Please enter a positive number.")
        except ValueError:
            print("Invalid input. Please enter a valid number.")

    for i in range(num_videos):
        print(f"Generating video {i + 1}/{num_videos}...")
        result = create_short_video(automatedvidgen_path)
        if result is not None:
            output_file, selected_quote_index = result
            with open(quotes_file, 'r', encoding='utf-8') as f:
                quotes = f.readlines()
            update_quote_status(quotes_file, selected_quote_index, quotes)

            print(f"Uploading video {i + 1}/{num_videos} to YouTube...")
            upload_video_to_youtube(output_file, credentials_path)
        else:
            print(f"Skipping video {i + 1} due to an error.")

except Exception as e:
    print(f"An error occurred: {e}")

input("Press Enter to exit...")
