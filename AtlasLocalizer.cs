using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using BepInEx;
using BepInEx.Logging;
using BepInEx.Unity.IL2CPP;
using Il2CppInterop.Runtime.InteropTypes.Arrays;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

namespace HoloMahjong.PureZh.Localizer
{
    [BepInPlugin("local.holomahjong.purezh.atlas", "HoloMahjong Pure Zh Atlas", "0.5.2")]
    public sealed class Plugin : BasePlugin
    {
        internal static ManualLogSource Logger;
        internal static string AssetPath;
        public override void Load()
        {
            if (UnityEngine.Application.version != "1.0.0")
            {
                Log.LogWarning("Unrecognized game version; no textures will be changed.");
                return;
            }
            Logger = Log;
            AssetPath = Path.Combine(Path.GetDirectoryName(typeof(Plugin).Assembly.Location), "assets");
            AddComponent<AtlasLocalizer>();
            Log.LogInfo("Display-only Chinese atlas localizer initialized.");
        }
    }

    public sealed class AtlasLocalizer : MonoBehaviour
    {
        private sealed class Entry
        {
            internal readonly string Name, Key, Sha;
            internal readonly int Width, Height, Format;
            internal byte[] Bytes;
            internal Entry(string name, string key, int width, int height, int format, string sha)
            { Name=name; Key=key; Width=width; Height=height; Format=format; Sha=sha; }
        }
        private readonly Entry[] entries = new Entry[] {
            new Entry("sactx-0-2048x2048-DXT5|BC3-UIA_Common-a95cdb6f", "778F8FC447", 2048, 2048, 12, "c1f49499c47794873c65c18e46e8a3f1efbf42da6a2a93ef9cd72f7e0363a0d1"),
            new Entry("sactx-0-2048x2048-DXT5|BC3-UIA_Common-f8de9969", "778F8FC447", 2048, 2048, 12, "c1f49499c47794873c65c18e46e8a3f1efbf42da6a2a93ef9cd72f7e0363a0d1"),
            new Entry("sactx-0-1024x1024-DXT5|BC3-UIA_Home-5e34298f", "98C79DA85C", 1024, 1024, 12, "d5168a4c299632e91bb93419b5781959ee499488fb7b4d5e6e63313619d7b3ef"),
            new Entry("ET_HomeButtonAtlas_001_02_ik", "3CDAEBB45E", 1024, 512, 25, "b084c4a831f83f799e7106129a15dbba6fd0fca59e9e58295b05a7ba4e4638ff"),
            new Entry("EBA_30001", "7D9C061B00", 380, 188, 12, "5e9ab978876b6bfd2b5bc524e10165cad3380115600ae876f8c557c5ba744074"),
            new Entry("BeginnerMission_HomeBanner", "A53B8FE546", 380, 188, 12, "fe2d530b5b2d2a0ca8ed1889d6dfb759af18ee671e0158bcc04bffa8db09dc5b"),
            new Entry("ELO_30001", "FF5EBBC31E", 536, 180, 12, "fd5874e351326971fff4fd65ffaa259fef419a731f85d6ea56850a768f2a866e"),
            new Entry("LoginBonus_Logo01", "196CC929C3", 1080, 140, 12, "c663c8d3855ef802cf00d5f8bf030e997a31d8a179e2bd24263a3cf7781b0e5e"),
            new Entry("HOB_400030001", "18A89A0E47", 320, 100, 12, "c67ae6975f61f85f8ff2c2573e029fc26f7c2356d57cf3e2b62530e044276675"),
            new Entry("HOB_400030002", "2902EEF11F", 320, 100, 12, "958786a18b67882349434e382bfa9e39f8d84ac0f9a9aef88dc256eeedf6f532"),
            new Entry("HOB_400030003", "B79A354359", 320, 100, 12, "4002a76ff92e9afdadfbe7b33996eb636ea33c0eac2012e790019cebe017f374"),
            new Entry("HOB_400030004", "BE0C706786", 320, 100, 12, "98bef4313b2315a8ba5ad3e1fd1825c30da451212b6e8f6cb50f8de33f6285cf"),
            new Entry("HOB_400030005", "341B716B1B", 320, 100, 12, "8c0c8725b3a7167fb516b67dedd160a3567237575f2bd5c1b1f0d9c165822289"),
            new Entry("HOB_400030006", "3CE77DADE3", 320, 100, 12, "863317229499b975517c56258b5272f99a06e01ab1cca8f864605a54a3d99b39"),
            new Entry("HOB_400030007", "AF25A116C4", 320, 100, 12, "a52c1504d4693e80a96109fbd7ade21e8446f0d467b2fd4e0e7fb90403b283c0"),
            new Entry("HOB_400030008", "5CEAD33E7D", 320, 100, 12, "877f13a6c6b2791be68e0c7c218f3273f85e76936728b8a0091c8c935eb3b22e"),
            new Entry("HOB_400030009", "9EE7DD8465", 320, 100, 12, "7ae97aa5ea7a5fc167d34503295d065174e78a537c14ddecb6c43e1bb6c30dd9"),
            new Entry("HOB_400030010", "212C67E823", 320, 100, 12, "eb3087802aec694f4b450236fcb76f623228b8b73f244fab3d8bac35802038c3")
        };

        private readonly HashSet<int> tracked = new HashSet<int>();
        private Dictionary<string, Entry> byName;
        private float next;
        private bool failed;
        public AtlasLocalizer(IntPtr ptr) : base(ptr) { }

        public void Update()
        {
            if (failed || Time.realtimeSinceStartup < next) return;
            next=Time.realtimeSinceStartup+(tracked.Count>=entries.Length ? 4f : 1.25f);
            try
            {
                if (byName==null)
                {
                    byName=new Dictionary<string,Entry>(StringComparer.Ordinal);
                    foreach(var entry in entries)
                    {
                        byName.Add(entry.Name,entry);
                        if(entry.Name.Contains('|')) byName.Add(entry.Name.Replace('|','_'),entry);
                    }
                }
                foreach(var texture in Resources.FindObjectsOfTypeAll<Texture2D>())
                {
                    if(texture==null) continue;
                    var name=texture.name;
                    if(name==null || !byName.TryGetValue(name,out var entry) || !tracked.Add(texture.GetInstanceID())) continue;
                    try { Apply(texture,entry); }
                    catch(Exception error) { Plugin.Logger.LogWarning($"{name}: {error}"); }
                }
            }
            catch(Exception error)
            {
                failed=true;
                Plugin.Logger.LogWarning("No further atlas lookups: " + error);
            }
        }

        private static void Apply(Texture2D target, Entry entry)
        {
            if (target.width != entry.Width || target.height != entry.Height ||
                (int)target.format != entry.Format || target.mipmapCount != 1)
            {
                Plugin.Logger.LogWarning($"Atlas metadata mismatch: {target.name} ({target.width}x{target.height}, {target.format}, {target.mipmapCount} mips).");
                return;
            }
            if ((SystemInfo.copyTextureSupport & UnityEngine.Rendering.CopyTextureSupport.Basic)==0)
            {
                Plugin.Logger.LogWarning("GPU does not support same-format texture copies.");
                return;
            }
            if (entry.Bytes==null)
            {
                byte[] raw=File.ReadAllBytes(Path.Combine(Plugin.AssetPath,entry.Key+".bin"));
                if (raw.Length!=entry.Width*entry.Height ||
                    !Convert.ToHexString(SHA256.HashData(raw)).Equals(entry.Sha,StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Local atlas does not match the generated manifest.");
                entry.Bytes=raw;
            }
            var staging=new Texture2D(entry.Width,entry.Height,target.graphicsFormat,TextureCreationFlags.None);
            try
            {
                staging.LoadRawTextureData((Il2CppStructArray<byte>)entry.Bytes);
                staging.Apply(false,true);
                Graphics.CopyTexture(staging,target);
                Plugin.Logger.LogInfo($"Replaced {target.name} ({target.width}x{target.height}, {target.graphicsFormat})");
            }
            finally { UnityEngine.Object.Destroy(staging); }
        }
    }
}
