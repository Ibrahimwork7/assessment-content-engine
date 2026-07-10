from assessment_content_engine.supabase import get_supabase_client

client = get_supabase_client()

response = client.table("datasets").select("*").execute()

print(response.data)
