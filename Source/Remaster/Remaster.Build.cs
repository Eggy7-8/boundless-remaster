using UnrealBuildTool;

public class Remaster : ModuleRules
{
	public Remaster(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "Json", "Slate", "SlateCore", "ApplicationCore", "AudioExtensions", "ProceduralMeshComponent" });
	}
}
