"""Quick check that the companion radio answers over USB: prints self info and contacts."""
import asyncio
import sys

from meshcore import MeshCore, EventType


async def main(port: str) -> None:
    mc = await MeshCore.create_serial(port, 115200, debug=False)
    try:
        print("SELF:", mc.self_info)
        res = await mc.commands.get_contacts()
        if res.type == EventType.ERROR:
            print("contacts error:", res.payload)
        else:
            for c in res.payload.values():
                print(f"  {c.get('adv_name')!r:30} type={c.get('type')} "
                      f"lat={c.get('adv_lat')} lon={c.get('adv_lon')} key={c.get('public_key','')[:12]}")
        print("time:", await mc.commands.get_time())
    finally:
        await mc.disconnect()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "COM4"))
