from google import genai
import time

# --- YAHAN APNI DETAILS DAALEIN ---
API_KEY = "AIzaSyCAABa3JvE9gQ921PzjCOMOboeXAzbqriM"
VIDEO_PATH = r"C:\Users\HELLO\Videos\sounds\web\VID_20260615_102824.mp4"
MODEL_NAME = "gemini-2.5-flash"
# ----------------------------------

client = genai.Client(api_key=API_KEY)

def run_test():
    try:
        # 1. Upload (yahan 'file=' parameter ka istemal karein)
        print(f"Uploading {VIDEO_PATH}...")
        video_file = client.files.upload(file=VIDEO_PATH)
        
        # 2. Wait for processing
        print("Processing...", end="")
        while video_file.state.name == "PROCESSING":
            print(".", end="", flush=True)
            time.sleep(2)
            video_file = client.files.get(name=video_file.name)
        
        # 3. Analyze
        print("\nAnalyzing...")
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[video_file, "Is video mein kya ho raha hai? Short mein batayein."]
        )
        
        print("\n--- RESULT ---")
        print(response.text)
        
        # 4. Cleanup
        client.files.delete(name=video_file.name)
        print("\nCleanup done.")

    except Exception as e:
        print(f"\nError: {e}")

if __name__ == "__main__":
    run_test()