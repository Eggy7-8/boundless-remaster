using UnrealBuildTool;

public class Remaster : ModuleRules
{
	public Remaster(ReadOnlyTargetRules Target) : base(Target)
	{
		bUseUnity = false;
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false; // These source files have independent translation-unit helpers.
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "Json", "Slate", "SlateCore", "ApplicationCore", "AudioExtensions", "ProceduralMeshComponent" });
	}
}
