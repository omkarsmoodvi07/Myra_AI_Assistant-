import urllib.request
import urllib.parse
import re
import webbrowser

def play_youtube_video(search_query):
    """
    Searches YouTube and instantly plays the first video result.
    Bypasses UI clicking by directly extracting the video ID.
    """
    try:
        query_string = urllib.parse.urlencode({"search_query": search_query})
        html_content = urllib.request.urlopen("https://www.youtube.com/results?" + query_string)
        search_results = re.findall(r'/watch\?v=(.{11})', html_content.read().decode())
        
        if search_results:
            # Reconstruct the direct watch URL
            video_url = "https://www.youtube.com/watch?v=" + search_results[0]
            webbrowser.open(video_url)
            return f"✅ Success: Playing '{search_query}' on YouTube right now."
        else:
            return "❌ Error: Could not find any videos for that search."
    except Exception as e:
        return f"❌ Error playing YouTube video: {e}"