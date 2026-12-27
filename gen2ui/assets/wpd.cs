// Deletes files on a portable device through the Windows Portable Devices API. The shell cannot: over MTP it
// asks before every delete and every overwrite, whatever flags it is given. Compiled by mtp.ps1.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace Gen2Ui {
  [StructLayout(LayoutKind.Sequential, Pack = 4)] public struct PropertyKey { public Guid fmtid; public uint pid; }
  [StructLayout(LayoutKind.Sequential)] public struct PropVariant { public ushort vt, r1, r2, r3; public IntPtr p, q; }

  // Only the methods used are described; the ones before them hold their place in the table.
  [ComImport, Guid("625e2df8-6392-4cf0-9ad1-3cfa5f17775c"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IPortableDevice {
    void Open([MarshalAs(UnmanagedType.LPWStr)] string id, IPortableDeviceValues client);
    void SendCommand();
    void Content(out IPortableDeviceContent content);
    void Capabilities();
    void Cancel();
    void Close();
  }
  [ComImport, Guid("6a96ed84-7c73-4480-9938-bf5af477d426"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IPortableDeviceContent {
    void EnumObjects(uint flags, [MarshalAs(UnmanagedType.LPWStr)] string parent, IntPtr filter, out IEnumPortableDeviceObjectIDs ids);
    void Properties(out IPortableDeviceProperties properties);
    void Transfer();
    void CreateObjectWithPropertiesOnly();
    void CreateObjectWithPropertiesAndData();
    void Delete(uint options, IPortableDevicePropVariantCollection ids, IntPtr results);
  }
  [ComImport, Guid("10ece955-cf41-4728-bfa0-41eedf1bbf19"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IEnumPortableDeviceObjectIDs {
    [PreserveSig] int Next(uint count, out IntPtr id, out uint fetched);
  }
  [ComImport, Guid("7f6d695c-03df-4439-a809-59266beee3a6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IPortableDeviceProperties {
    void GetSupportedProperties();
    void GetPropertyAttributes();
    [PreserveSig] int GetValues([MarshalAs(UnmanagedType.LPWStr)] string id, IntPtr keys, out IPortableDeviceValues values);
  }
  [ComImport, Guid("6848f6f2-3155-4f86-b6f5-263eeeab3143"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IPortableDeviceValues {
    void GetCount();
    void GetAt();
    void SetValue();
    void GetValue();
    void SetStringValue();
    [PreserveSig] int GetStringValue(ref PropertyKey key, out IntPtr value);
  }
  [ComImport, Guid("89b2e422-4f1b-4316-bcef-a44afea83eb3"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IPortableDevicePropVariantCollection {
    void GetCount();
    void GetAt();
    void Add(ref PropVariant value);
  }

  public class Portable : IDisposable {
    static readonly Guid Obj = new Guid("ef6b490d-5cd8-437a-affc-da8b60ee4a3c");
    readonly IPortableDevice device;
    readonly IPortableDeviceContent content;
    readonly IPortableDeviceProperties properties;

    static object Make(string clsid) { return Activator.CreateInstance(Type.GetTypeFromCLSID(new Guid(clsid))); }

    public Portable(string id) {
      device = (IPortableDevice)Make("728a21c5-3d9e-48d7-9810-864848f0f404");
      device.Open(id, (IPortableDeviceValues)Make("0c15d503-d017-47ce-9016-7b3f978721cc"));
      device.Content(out content);
      content.Properties(out properties);
    }

    public void Dispose() { device.Close(); }

    static string Take(IntPtr p) { string s = Marshal.PtrToStringUni(p); Marshal.FreeCoTaskMem(p); return s; }

    static string Text(IPortableDeviceValues v, uint pid) {
      PropertyKey k = new PropertyKey { fmtid = Obj, pid = pid }; IntPtr p;
      return v.GetStringValue(ref k, out p) == 0 ? Take(p) : null;
    }

    List<string> Children(string parent) {
      IEnumPortableDeviceObjectIDs e; IntPtr p; uint n;
      content.EnumObjects(0, parent, IntPtr.Zero, out e);
      List<string> found = new List<string>();
      while (e.Next(1, out p, out n) == 0 && n == 1) found.Add(Take(p));
      return found;
    }

    // The object id of storage/folder/.../file, or null.
    public string Find(string storage, string path) {
      string at = "DEVICE";
      foreach (string name in (storage + "/" + path).Split('/')) {
        string next = null;
        foreach (string id in Children(at)) {
          IPortableDeviceValues v;
          if (properties.GetValues(id, IntPtr.Zero, out v) != 0) continue;   // some entries cannot be read
          // 12: the file name, 4: the display name (all a storage has)
          if (string.Equals(Text(v, 12), name, StringComparison.OrdinalIgnoreCase) ||
              string.Equals(Text(v, 4), name, StringComparison.OrdinalIgnoreCase)) { next = id; break; }
        }
        if (next == null) return null;
        at = next;
      }
      return at;
    }

    // Deletes one file; a folder with something in it is refused (no recursion).
    public bool Delete(string storage, string path) {
      string id = Find(storage, path);
      if (id == null) return false;
      IPortableDevicePropVariantCollection ids =
        (IPortableDevicePropVariantCollection)Make("08a99e2f-6d6d-4b80-af5a-baf2bcbe4cb9");
      PropVariant v = new PropVariant { vt = 31, p = Marshal.StringToCoTaskMemUni(id) };
      try { ids.Add(ref v); content.Delete(0, ids, IntPtr.Zero); } finally { Marshal.FreeCoTaskMem(v.p); }
      return true;
    }
  }
}
