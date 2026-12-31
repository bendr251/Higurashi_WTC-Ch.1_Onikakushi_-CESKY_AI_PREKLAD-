using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

class Program
{
    static readonly string[] TargetTypePrefixes = new[]
    {
        "MOD.Scripts.UI.MODMenu",
        "MOD.Scripts.UI.MODKeyboardShortcuts",
        "MOD.Scripts.UI.MODActions",
        "MOD.Scripts.UI.MODToaster",
        "MOD.Scripts.UI.MODRadio",
        "MOD.Scripts.UI.MODMainUIController",
        "MOD.Scripts.Core.Audio.MODAudioTracking",
    };

    static bool IsTargetType(TypeDefinition t)
    {
        return TargetTypePrefixes.Any(p => t.FullName.StartsWith(p, StringComparison.Ordinal));
    }

    static IEnumerable<TypeDefinition> AllTypes(ModuleDefinition mod)
    {
        foreach (var t in mod.Types)
        {
            yield return t;
            foreach (var nt in WalkNested(t))
                yield return nt;
        }
    }

    static IEnumerable<TypeDefinition> WalkNested(TypeDefinition t)
    {
        foreach (var nt in t.NestedTypes)
        {
            yield return nt;
            foreach (var sub in WalkNested(nt))
                yield return sub;
        }
    }

    static int Main(string[] args)
    {
        if (args.Length < 2)
        {
            Console.WriteLine("Usage: dll_patcher dump <dll> <out.json>");
            Console.WriteLine("       dll_patcher patch <in.dll> <map.json> <out.dll>");
            return 1;
        }

        string cmd = args[0];
        string dllPath = args[1];
        string managedDir = Path.GetDirectoryName(dllPath)!;

        var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(managedDir);
        resolver.AddSearchDirectory(@"E:\Higurashi Překlad\Higurashi When They Cry\HigurashiEp01_Data\Managed");
        var rp = new ReaderParameters { AssemblyResolver = resolver };

        if (cmd == "dump")
        {
            string outJson = args[2];
            using var asm = AssemblyDefinition.ReadAssembly(dllPath, rp);
            var list = new List<object>();
            var seen = new HashSet<string>();

            foreach (var t in AllTypes(asm.MainModule).Where(IsTargetType))
            {
                foreach (var m in t.Methods.Where(x => x.HasBody))
                {
                    foreach (var ins in m.Body.Instructions)
                    {
                        if (ins.OpCode == OpCodes.Ldstr && ins.Operand is string s)
                        {
                            if (string.IsNullOrWhiteSpace(s)) continue;
                            string key = t.FullName + "||" + s;
                            if (!seen.Add(key)) continue;
                            list.Add(new { type = t.FullName, method = m.Name, text = s });
                        }
                    }
                }
            }

            File.WriteAllText(outJson, JsonSerializer.Serialize(list, new JsonSerializerOptions { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
            Console.WriteLine($"Dumped {list.Count} unique strings from MOD UI types to {outJson}");
            return 0;
        }
        else if (cmd == "patch")
        {
            string mapPath = args[2];
            string outDll = args[3];
            var map = JsonSerializer.Deserialize<Dictionary<string, string>>(File.ReadAllText(mapPath))!;

            using var asm = AssemblyDefinition.ReadAssembly(dllPath, rp);
            int replaced = 0;
            var hitKeys = new HashSet<string>();

            foreach (var t in AllTypes(asm.MainModule).Where(IsTargetType))
            {
                foreach (var m in t.Methods.Where(x => x.HasBody))
                {
                    foreach (var ins in m.Body.Instructions)
                    {
                        if (ins.OpCode == OpCodes.Ldstr && ins.Operand is string s)
                        {
                            if (map.TryGetValue(s, out string? cz) && cz != null)
                            {
                                ins.Operand = cz;
                                replaced++;
                                hitKeys.Add(s);
                            }
                        }
                    }
                }
            }

            asm.Write(outDll);
            var missed = map.Keys.Where(k => !hitKeys.Contains(k)).ToList();
            Console.WriteLine($"Patched {replaced} ldstr occurrences ({hitKeys.Count}/{map.Count} unique strings) -> {outDll}");
            if (missed.Count > 0)
            {
                Console.WriteLine($"[WARN] {missed.Count} map entries not matched:");
                foreach (var mk in missed.Take(10))
                    Console.WriteLine("  - " + mk);
            }
            return 0;
        }

        Console.WriteLine("Unknown command: " + cmd);
        return 1;
    }
}
