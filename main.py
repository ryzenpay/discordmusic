import asyncio
import os
import discord
from discord.ext import commands
import yt_dlp as youtube_dl
import traceback
import logging
logging.basicConfig(level=int(os.getenv("LEVEL", 20)))

TOKEN = os.getenv("TOKEN")
PREFIX = os.getenv("PREFIX", "$")
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
client = commands.Bot(command_prefix=PREFIX, intents=intents)

ytdl_format_options = {
    "format": "bestaudio",
    "restrictfilenames": True,
    "noplaylist": True,
    "nocheckcertificate": True,
    "ignoreerrors": False,
    "logtostderr": False,
    "quiet": True,
    "no_warnings": True,
    "default_search": "auto",
    "source_address": "0.0.0.0",
}

ffmpeg_options = {"options": "-vn"}

ytdl = youtube_dl.YoutubeDL(ytdl_format_options)

class YTDLSource(discord.PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)
        self.data = data
        self.title = data.get("title")

    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        loop = loop or asyncio.get_event_loop()
        data = await loop.run_in_executor(
            None, lambda: ytdl.extract_info(url, download=not stream)
        )
        if "entries" in data:
            data = data["entries"][0]
            
        filename = data["url"] if stream else ytdl.prepare_filename(data)
        
        # Create the FFmpeg player here to catch errors early
        return cls(discord.FFmpegPCMAudio(filename, **ffmpeg_options), data=data)


@client.event
async def on_ready():
    print(f"We have logged in as {client.user}")
    await client.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching, name="Music Controls"
        )
    )


@client.command()
async def join(ctx):
    voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
    if not voice:
        await ctx.message.author.voice.channel.connect()
        await ctx.message.add_reaction("✅")
    else:
        await voice.disconnect()
        await ctx.message.author.voice.channel.connect()
        await ctx.message.add_reaction("✅")


@client.command()
async def leave(ctx):
    voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
    if voice:
        await voice.disconnect()
        await ctx.message.add_reaction("✅")
    else:
        await ctx.message.add_reaction("🚫")


@client.command()
async def pause(ctx):
    voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
    if voice and (voice.is_playing() or voice.is_paused()):
        voice.toggle_pause()
        await ctx.message.add_reaction("✅")
    else:
        await ctx.message.add_reaction("🚫")


@client.command()
async def stop(ctx):
    voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
    if voice:
        await voice.stop()
        await ctx.message.add_reaction("✅")
    else:
        await ctx.message.add_reaction("🚫")


@client.command()
async def play(ctx, *, url):
    try:
        voice_channel = ctx.message.author.voice.channel
        voice = discord.utils.get(client.voice_clients, guild=ctx.guild)
        async with ctx.typing():
            if not voice:
                voice = await voice_channel.connect()
            else:
                if voice.is_paused() and not url:
                    voice.resume()
                    await ctx.message.add_reaction("✅")
                    return
                elif voice.is_playing() or voice.is_paused():
                    voice.stop()
                elif not url:
                    await ctx.message.add_reaction("🚫")
                    logging.debug("missing url")
                    return
            player = await YTDLSource.from_url(url, loop=client.loop, stream=True)
            voice.play(player, after=lambda e: print(f'Player error: {e}') if e else None)
            logging.info(f"playing {player.title}")
            await ctx.message.add_reaction("✅")
    except Exception as e:
        print(f"Error in play: {e}")
        print(traceback.format_exc())

client.run(TOKEN)