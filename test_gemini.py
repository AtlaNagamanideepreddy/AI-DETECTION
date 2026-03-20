import os
import google.generativeai as genai

genai.configure(api_key="AIzaSyBklxFYg17JLYgnyAk46685IrpDxXeO9LU")
try:
    model = genai.GenerativeModel("gemini-1.5-flash")
    result = model.generate_content("Say hi")
    print("1.5 SUCCESS:", result.text)
except Exception as e:
    print("1.5 FAILED:", e)

try:
    model2 = genai.GenerativeModel("gemini-2.5-flash")
    result2 = model2.generate_content("Say hi")
    print("2.5 SUCCESS:", result2.text)
except Exception as e:
    print("2.5 FAILED:", e)
