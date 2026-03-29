import disnake
from disnake.ext import commands, tasks
from supabase import create_client
from datetime import time
import os

# --- Setup ---
intents = disnake.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

# --- Helpers ---
def get_or_create_user(user_id: str) -> dict:
    res = supabase.table("tickets").select("*").eq("user_id", user_id).execute()
    if res.data:
        return res.data[0]
    new = {"user_id": user_id, "vc_tickets": 0, "text_tickets": 0}
    supabase.table("tickets").insert(new).execute()
    return new

# --- Events ---
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    daily_bump.start()

# --- Daily midnight bump (UTC) ---
@tasks.loop(time=time(hour=0, minute=0))
async def daily_bump():
    res = supabase.table("tickets").select("user_id, vc_tickets, text_tickets").execute()
    for row in res.data:
        supabase.table("tickets").update({
            "vc_tickets":   row["vc_tickets"]   + 3,
            "text_tickets": row["text_tickets"] + 3,
        }).eq("user_id", row["user_id"]).execute()
    print(f"Bumped tickets for {len(res.data)} users.")

# --- Commands ---
@bot.command()
async def ticket(ctx):
    user = get_or_create_user(str(ctx.author.id))

    embed = disnake.Embed(
        title="Your Tickets",
        color=disnake.Color.blurple()
    )
    embed.set_author(
        name=ctx.author.display_name,
        icon_url=ctx.author.display_avatar.url
    )
    embed.add_field(name="VC Tickets",   value=str(user["vc_tickets"]),   inline=True)
    embed.add_field(name="Text Tickets", value=str(user["text_tickets"]), inline=True)
    embed.set_footer(text="Tickets increase by 3 every day at midnight UTC.")

    await ctx.send(embed=embed)

bot.run(os.getenv("DISCORD_TOKEN"))