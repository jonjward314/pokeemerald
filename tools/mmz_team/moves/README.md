# Zero team move art

The six level-80 moves and 17 signatures have 37 distinct indexed sheets with 112 cels. Each folder contains one move and its timing notes. Dash Strike and Saber Combo also use the Saber Slash arc.

These are source assets. The existing battle scripts still play their current effects. To use a sheet in battle, register its tile data and palette, then reference them from the move animation. Handle mirroring, motion, tinting, sound and target shakes in the battle script.

## Sheet format

Read frames from top to bottom. The manifest lists each filename relative to the directory containing this folder. Width and height are per cel. Hold is measured in game frames at 60 Hz. Bytes gives the uncompressed tile size of the entire sheet at 4 bits per pixel, excluding its 32-byte palette.

Every PNG embeds 16 unique GBA colors at steps of eight with slot 0 transparent. A sheet keeps its palette across all its frames. Each note gives a suggested sequence and timing, with a loading plan for moves above the suggested 4 KiB tile budget. Keep the compressed file size separate from the live tile cost.

## Verification

The project gbagfx tool converted all 37 PNGs to 4bpp and gbapal. Decoded tile indices matched every source pixel and all palette entries remained distinct. Playback and VRAM use still need testing after script integration.
