using UnrealBuildTool;

public class BoundlessRemasterTarget : TargetRules
{
	public BoundlessRemasterTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Remaster");
	}
}
