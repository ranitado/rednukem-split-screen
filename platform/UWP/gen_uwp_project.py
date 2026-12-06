#!/usr/bin/env python3
"""Generate rednukem-uwp.vcxproj (Xbox Series / UWP build) from the desktop projects.

The desktop projects in platform/Windows stay the source of truth for the file
lists: this script reads them, drops files that only make sense on Win32
desktop, and writes a single UWP application project that compiles everything.

Run it again whenever files are added to or removed from the desktop projects:

    python platform/UWP/gen_uwp_project.py
"""

import os
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
WINDOWS = os.path.join(HERE, "..", "Windows")
NS = "{http://schemas.microsoft.com/developer/msbuild/2003}"

# (desktop project, object subdir, extra per-file defines, files to drop on UWP)
PROJECTS = [
    ("build.vcxproj", "build", "", {
        "winlayer.cpp", "rawinput.cpp", "sdlayer12.cpp", "sdlkeytrans.cpp",
        "dynamicgtk.cpp", "gtkbits.cpp", "wiibits.cpp",
        "winbits.cpp",  # replaced by uwpbits.cpp
    }),
    ("audiolib.vcxproj", "audiolib", "", {
        "driver_alsa.cpp", "driver_directsound.cpp", "driver_winmm.cpp",
        "music_external.cpp",
    }),
    ("mact.vcxproj", "mact", "", set()),
    ("glad.vcxproj", "glad", "", {"glad_wgl.c"}),
    ("imgui.vcxproj", "imgui", "", {"imgui_impl_win32.cpp"}),
    ("libxmp-lite.vcxproj", "libxmp", "HAVE_ROUND;LIBXMP_CORE_PLAYER;LIBXMP_NO_PROWIZARD;LIBXMP_NO_DEPACKERS;BUILDING_STATIC", set()),
    ("rednukem.vcxproj", "rr", "", {
        "startgtk.game.cpp", "startwin.game.cpp", "mdump.cpp",
    }),
]

# UWP-only sources that have no desktop counterpart in the projects above.
EXTRA_SOURCES = [
    (r"..\..\source\build\src\uwpbits.cpp", "build", ""),
]

COMMON_DEFINES = ";".join([
    "_CRT_SECURE_NO_WARNINGS", "_CRT_NONSTDC_NO_WARNINGS", "WIN32", "NOASM=1",
    "RENDERTYPESDL=1", "MIXERTYPESDL=1", "SDL_USEFOLDER", "SDL_TARGET=2",
    "USE_OPENGL=1", "POLYMER=1", "HAVE_VORBIS", "HAVE_XMP", "NOONE_EXTENSIONS=1",
    "EDUKE32_UWP=1", "_WIN32_WINNT=0x0A00", "WINVER=0x0A00",
])

INCLUDE_DIRS = ";".join([
    r"$(ProjectDir)include",            # UWP SDL2 headers first (<SDL2/SDL.h>)
    r"$(ProjectDir)include\SDL2",       # ... and bare <SDL.h> (imgui)
    r"..\Windows\include",
    r"..\..\source\build\include",
    r"..\..\source\mact\include",
    r"..\..\source\audiolib\include",
    r"..\..\source\glad\include",
    r"..\..\source\libxmp-lite\include",
    r"..\..\source\libxmp-lite\include\libxmp-lite",
    r"..\..\source\imgui\include",
    r"..\..\source\libsmackerdec\include",
    r"..\..\source\hmpplay\include",
])

# Runtime DLLs placed at the package root: SDL2 for UWP, Mesa-UWP OpenGL, and the
# DXIL validator from the Windows SDK redist folder (Mesa's D3D12 driver loads it to
# sign the shaders it compiles; unsigned DXIL can be rejected by D3D12).
RUNTIME_DLLS = ["SDL2.dll", "opengl32.dll", "libgallium_wgl.dll", "libglapi.dll", "z-1.dll", "dxil.dll"]

# Development build with the in-game feedback tool (source/rr/src/devfeedback.cpp):
#     msbuild platform/UWP/rednukem-uwp.vcxproj ... -p:RednukemDevFeedback=true
# Defines REDNUKEM_DEVFEEDBACK, and keeps the dev build apart from the release one: its own
# objects, output and AppPackages\dev folder, and its own package identity (".Dev", shown as
# "(dev)"), so it installs next to the release app with a LocalState of its own. The dev manifest
# is made from Package.appxmanifest at build time, so it always has the release manifest's version.
DEV_FEEDBACK_XML = r'''  <PropertyGroup Condition="'$(RednukemDevFeedback)'=='true'">
    <OutDir>$(ProjectDir)bin\$(Platform)\$(Configuration)-dev\</OutDir>
    <IntDir>$(ProjectDir)obj\$(Platform)\$(Configuration)-dev\</IntDir>
    <AppxPackageDir>$(ProjectDir)AppPackages\dev\</AppxPackageDir>
    <RednukemDevManifest>$(ProjectDir)obj\$(Platform)\$(Configuration)-dev\Package.dev.appxmanifest</RednukemDevManifest>
  </PropertyGroup>
  <ItemDefinitionGroup Condition="'$(RednukemDevFeedback)'=='true'">
    <ClCompile>
      <PreprocessorDefinitions>REDNUKEM_DEVFEEDBACK=1;%(PreprocessorDefinitions)</PreprocessorDefinitions>
    </ClCompile>
  </ItemDefinitionGroup>
  <Target Name="RednukemDevManifest" BeforeTargets="PrepareForBuild" Condition="'$(RednukemDevFeedback)'=='true'">
    <PropertyGroup>
      <_RednukemManifest>$([System.IO.File]::ReadAllText('$(ProjectDir)Package.appxmanifest'))</_RednukemManifest>
      <_RednukemManifest>$(_RednukemManifest.Replace('Name="Ranitado.RednukemSplitScreen"', 'Name="Ranitado.RednukemSplitScreen.Dev"'))</_RednukemManifest>
      <_RednukemManifest>$(_RednukemManifest.Replace('PhoneProductId="6d3b6f0e-', 'PhoneProductId="6d3b6f0f-'))</_RednukemManifest>
      <_RednukemManifest>$(_RednukemManifest.Replace('>Duke Nukem 64 Split-Screen&lt;', '>Duke Nukem 64 Split-Screen (dev)&lt;'))</_RednukemManifest>
      <_RednukemManifest>$(_RednukemManifest.Replace('DisplayName="Duke Nukem 64 Split-Screen"', 'DisplayName="Duke Nukem 64 Split-Screen (dev)"'))</_RednukemManifest>
    </PropertyGroup>
    <MakeDir Directories="$(IntDir)" />
    <WriteLinesToFile File="$(RednukemDevManifest)" Lines="$(_RednukemManifest)" Overwrite="true" WriteOnlyWhenDifferent="true" />
  </Target>
'''

# Game files shipped inside the package (paths relative to the repo root).
GAME_FILES = ["dn64widescreen.pk3", "dn64newepisode.pk3", "splitscreen_levelthumbs.def"]
GAME_DIRS = ["levelthumbs"]


def read_project(name):
    root = ET.parse(os.path.join(WINDOWS, name)).getroot()
    compiles, custom = [], []
    for item in root.iter(NS + "ClCompile"):
        inc = item.get("Include")
        if not inc or "$(IntermediateOutputPath)" in inc:
            continue
        excluded = False
        for child in item:
            if child.tag == NS + "ExcludedFromBuild" and (child.text or "").lower() == "true":
                cond = child.get("Condition", "")
                if not cond or ("Release" in cond and "x64" in cond):
                    excluded = True
        compiles.append((inc, excluded))
    for item in root.iter(NS + "CustomBuild"):
        custom.append(item)
    return compiles, custom


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def main():
    items = []
    custom_xml = []
    generated = []
    for proj, group, defines, drop in PROJECTS:
        compiles, custom = read_project(proj)
        for inc, excluded in compiles:
            base = inc.replace("\\", "/").split("/")[-1]
            if excluded or base in drop:
                continue
            items.append((inc, group, defines))
        for cb in custom:
            inc = cb.get("Include")
            cmd = outputs = msg = None
            for child in cb:
                tag = child.tag.replace(NS, "")
                if tag == "Command":
                    cmd = child.text
                elif tag == "Outputs":
                    outputs = child.text
                elif tag == "Message":
                    msg = child.text
            custom_xml.append(
                f'    <CustomBuild Include="{esc(inc)}">\n'
                f'      <FileType>Document</FileType>\n'
                + (f'      <Message>{esc(msg)}</Message>\n' if msg else "")
                + f'      <Command>{esc(cmd)}</Command>\n'
                f'      <Outputs>{esc(outputs)}</Outputs>\n'
                f'    </CustomBuild>\n')
            fname = inc.replace("\\", "/").split("/")[-1]
            generated.append((f"$(IntermediateOutputPath){fname}.cpp", group, ""))

    out = []
    w = out.append
    w('<?xml version="1.0" encoding="utf-8"?>\n')
    w('<!-- GENERATED by gen_uwp_project.py from platform/Windows/*.vcxproj. Do not edit by hand. -->\n')
    w('<Project DefaultTargets="Build" ToolsVersion="17.0" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">\n')
    w('  <ItemGroup Label="ProjectConfigurations">\n')
    for cfg in ("Debug", "Release"):
        w(f'    <ProjectConfiguration Include="{cfg}|x64">\n      <Configuration>{cfg}</Configuration>\n      <Platform>x64</Platform>\n    </ProjectConfiguration>\n')
    w('  </ItemGroup>\n')
    w('''  <PropertyGroup Label="Globals">
    <ProjectGuid>{6D3B6F0E-2B57-4C59-9E2A-5A7D0B1C64E1}</ProjectGuid>
    <RootNamespace>RednukemSplitScreen</RootNamespace>
    <DefaultLanguage>en-US</DefaultLanguage>
    <MinimumVisualStudioVersion>17.0</MinimumVisualStudioVersion>
    <AppContainerApplication>true</AppContainerApplication>
    <ApplicationType>Windows Store</ApplicationType>
    <ApplicationTypeRevision>10.0</ApplicationTypeRevision>
    <WindowsTargetPlatformVersion>10.0.22621.0</WindowsTargetPlatformVersion>
    <WindowsTargetPlatformMinVersion>10.0.19041.0</WindowsTargetPlatformMinVersion>
  </PropertyGroup>
  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.Default.props" />
  <PropertyGroup Label="Configuration">
    <ConfigurationType>Application</ConfigurationType>
    <PlatformToolset>v143</PlatformToolset>
    <CharacterSet>NotSet</CharacterSet>
  </PropertyGroup>
  <PropertyGroup Label="Configuration" Condition="'$(Configuration)'=='Debug'">
    <UseDebugLibraries>true</UseDebugLibraries>
  </PropertyGroup>
  <PropertyGroup Label="Configuration" Condition="'$(Configuration)'=='Release'">
    <UseDebugLibraries>false</UseDebugLibraries>
    <WholeProgramOptimization>true</WholeProgramOptimization>
  </PropertyGroup>
  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.props" />
  <PropertyGroup>
    <!-- AppContainer props force Unicode; the engine calls the ANSI Win32 APIs. -->
    <CharacterSet>NotSet</CharacterSet>
    <TargetName>rednukem-split-screen</TargetName>
    <OutDir>$(ProjectDir)bin\\$(Platform)\\$(Configuration)\\</OutDir>
    <IntDir>$(ProjectDir)obj\\$(Platform)\\$(Configuration)\\</IntDir>
    <AppxPackageDir>$(ProjectDir)AppPackages\\</AppxPackageDir>
    <AppxBundle>Never</AppxBundle>
    <UapAppxPackageBuildMode>SideloadOnly</UapAppxPackageBuildMode>
    <AppxPackageSigningEnabled>true</AppxPackageSigningEnabled>
    <PackageCertificateKeyFile>$(ProjectDir)rednukem-uwp_TemporaryKey.pfx</PackageCertificateKeyFile>
    <AppxAutoIncrementPackageRevision>false</AppxAutoIncrementPackageRevision>
    <GenerateAppInstallerFile>false</GenerateAppInstallerFile>
    <AppxSymbolPackageEnabled>false</AppxSymbolPackageEnabled>
    <CustomBuildBeforeTargets>BuildGenerateSources</CustomBuildBeforeTargets>
  </PropertyGroup>
''')
    w(f'''  <ItemDefinitionGroup>
    <ClCompile>
      <PreprocessorDefinitions>{COMMON_DEFINES};%(PreprocessorDefinitions)</PreprocessorDefinitions>
      <AdditionalIncludeDirectories>{INCLUDE_DIRS};%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories>
      <DisableSpecificWarnings>4996;4244;4018;4267</DisableSpecificWarnings>
      <AdditionalOptions>/J /bigobj /UUNICODE /U_UNICODE %(AdditionalOptions)</AdditionalOptions>
      <CompileAsWinRT>false</CompileAsWinRT>
      <SDLCheck>false</SDLCheck>
      <PrecompiledHeader>NotUsing</PrecompiledHeader>
      <MultiProcessorCompilation>true</MultiProcessorCompilation>
      <WarningLevel>Level3</WarningLevel>
      <ConformanceMode>true</ConformanceMode>
      <LanguageStandard>stdcpp14</LanguageStandard>
      <ExceptionHandling>SyncCThrow</ExceptionHandling>
      <FunctionLevelLinking>true</FunctionLevelLinking>
    </ClCompile>
    <Link>
      <SubSystem>Windows</SubSystem>
      <AdditionalLibraryDirectories>$(ProjectDir)lib\\$(Platform);%(AdditionalLibraryDirectories)</AdditionalLibraryDirectories>
      <AdditionalDependencies>SDL2.lib;WindowsApp.lib;%(AdditionalDependencies)</AdditionalDependencies>
      <GenerateWindowsMetadata>false</GenerateWindowsMetadata>
    </Link>
  </ItemDefinitionGroup>
  <ItemDefinitionGroup Condition="'$(Configuration)'=='Debug'">
    <ClCompile>
      <Optimization>Disabled</Optimization>
      <PreprocessorDefinitions>_DEBUG;%(PreprocessorDefinitions)</PreprocessorDefinitions>
      <DebugInformationFormat>ProgramDatabase</DebugInformationFormat>
      <BufferSecurityCheck>false</BufferSecurityCheck>
    </ClCompile>
    <Link>
      <GenerateDebugInformation>true</GenerateDebugInformation>
    </Link>
  </ItemDefinitionGroup>
  <ItemDefinitionGroup Condition="'$(Configuration)'=='Release'">
    <ClCompile>
      <Optimization>MaxSpeed</Optimization>
      <IntrinsicFunctions>true</IntrinsicFunctions>
      <FavorSizeOrSpeed>Speed</FavorSizeOrSpeed>
      <OmitFramePointers>true</OmitFramePointers>
      <PreprocessorDefinitions>NDEBUG;%(PreprocessorDefinitions)</PreprocessorDefinitions>
      <DebugInformationFormat>ProgramDatabase</DebugInformationFormat>
    </ClCompile>
    <Link>
      <LinkTimeCodeGeneration>UseLinkTimeCodeGeneration</LinkTimeCodeGeneration>
      <GenerateDebugInformation>true</GenerateDebugInformation>
    </Link>
  </ItemDefinitionGroup>
''')
    w(DEV_FEEDBACK_XML)
    w('  <ItemGroup>\n')
    # C++/CX (/ZW) is incompatible with /permissive- and /J.
    w('    <ClCompile Include="uwp_main.cpp">\n      <CompileAsWinRT>true</CompileAsWinRT>\n      <ConformanceMode>false</ConformanceMode>\n'
      '      <AdditionalOptions>/bigobj</AdditionalOptions>\n      <ObjectFileName>$(IntDir)uwp\\</ObjectFileName>\n    </ClCompile>\n')
    for inc, group, defines in items + EXTRA_SOURCES + generated:
        w(f'    <ClCompile Include="{esc(inc)}">\n')
        w(f'      <ObjectFileName>$(IntDir){group}\\</ObjectFileName>\n')
        if defines:
            w(f'      <PreprocessorDefinitions>{defines};%(PreprocessorDefinitions)</PreprocessorDefinitions>\n')
        w('    </ClCompile>\n')
    w('  </ItemGroup>\n')
    w('  <ItemGroup>\n')
    w(''.join(custom_xml))
    w('  </ItemGroup>\n')
    w('  <ItemGroup Condition="\'$(RednukemDevFeedback)\'!=\'true\'">\n    <AppxManifest Include="Package.appxmanifest">\n      <SubType>Designer</SubType>\n    </AppxManifest>\n  </ItemGroup>\n')
    w('  <ItemGroup Condition="\'$(RednukemDevFeedback)\'==\'true\'">\n    <AppxManifest Include="$(RednukemDevManifest)" />\n  </ItemGroup>\n')
    w('  <ItemGroup>\n')
    for asset in sorted(os.listdir(os.path.join(HERE, "Assets"))):
        w(f'    <Image Include="Assets\\{asset}" />\n')
    w('  </ItemGroup>\n')
    w('  <ItemGroup>\n')
    for dll in RUNTIME_DLLS:
        w(f'    <None Include="bin\\$(Platform)\\{dll}">\n      <DeploymentContent>true</DeploymentContent>\n      <Link>{dll}</Link>\n    </None>\n')
    repo = os.path.join(HERE, "..", "..")
    for f in GAME_FILES:
        w(f'    <None Include="..\\..\\{f}">\n      <DeploymentContent>true</DeploymentContent>\n      <Link>{f}</Link>\n    </None>\n')
    for d in GAME_DIRS:
        for name in sorted(os.listdir(os.path.join(repo, d))):
            w(f'    <None Include="..\\..\\{d}\\{name}">\n      <DeploymentContent>true</DeploymentContent>\n      <Link>{d}\\{name}</Link>\n    </None>\n')
    w('  </ItemGroup>\n')
    w('  <Import Project="$(VCTargetsPath)\\Microsoft.Cpp.targets" />\n')
    w('</Project>\n')

    path = os.path.join(HERE, "rednukem-uwp.vcxproj")
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write("".join(out))
    print(f"wrote {path}: {len(items) + len(generated) + 1} sources")


if __name__ == "__main__":
    main()
