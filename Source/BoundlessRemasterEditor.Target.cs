using UnrealBuildTool;

public class BoundlessRemasterEditorTarget : TargetRules
{
	public BoundlessRemasterEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Remaster");
	}
}
