using System.IO;
using UnrealBuildTool;

public class RampLabIntegration : ModuleRules
{
    public RampLabIntegration(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        CppStandard = CppStandardVersion.Cpp23;
        bEnableExceptions = true;

        PublicDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "CesiumRuntime", "InputCore", "Slate", "SlateCore",
            "Sockets", "Networking", "Json"
        });
        PrivateDependencyModuleNames.AddRange(new[] { "ProceduralMeshComponent", "MovieSceneCapture" });

        string RepositoryRoot = Path.GetFullPath(Path.Combine(ModuleDirectory, "..", "..", "..", ".."));
        string CoreBuild = Path.Combine(RepositoryRoot, "build-unreal-core-v143");
        PublicIncludePaths.Add(Path.Combine(RepositoryRoot, "include"));

        string[] CoreLibraries = {
            Path.Combine(CoreBuild, "Release", "airside_sim.lib"),
            Path.Combine(CoreBuild, "Release", "airside_autonomy.lib"),
            Path.Combine(CoreBuild, "Release", "airside_autonomy_scenario.lib"),
            Path.Combine(CoreBuild, "Release", "airside_scenario.lib"),
            Path.Combine(CoreBuild, "_deps", "yaml-cpp-build", "Release", "yaml-cpp.lib")
        };
        PublicAdditionalLibraries.AddRange(CoreLibraries);
        ExternalDependencies.AddRange(CoreLibraries);

        RuntimeDependencies.Add(
            "$(TargetOutputDir)/Scenarios/baseline.yaml",
            Path.Combine(RepositoryRoot, "scenarios", "baseline.yaml"));
        RuntimeDependencies.Add(
            "$(TargetOutputDir)/Scenarios/ramplab_demo_airport.yaml",
            Path.Combine(RepositoryRoot, "scenarios", "ramplab_demo_airport.yaml"));
        RuntimeDependencies.Add(
            "$(TargetOutputDir)/Scenarios/high_capacity.yaml",
            Path.Combine(RepositoryRoot, "scenarios", "high_capacity.yaml"));
        RuntimeDependencies.Add(
            "$(TargetOutputDir)/Scenarios/autonomy_tug.yaml",
            Path.Combine(RepositoryRoot, "scenarios", "autonomy_tug.yaml"));
        RuntimeDependencies.Add(
            "$(TargetOutputDir)/Scenarios/autonomy_sensor_validation.yaml",
            Path.Combine(RepositoryRoot, "scenarios", "autonomy_sensor_validation.yaml"));
        RuntimeDependencies.Add("$(TargetOutputDir)/Scenarios/autonomy_fleet.yaml",Path.Combine(RepositoryRoot,"scenarios","autonomy_fleet.yaml"));
        RuntimeDependencies.Add("$(TargetOutputDir)/Scenarios/autonomy_fleet_fault.yaml",Path.Combine(RepositoryRoot,"scenarios","autonomy_fleet_fault.yaml"));
        RuntimeDependencies.Add("$(TargetOutputDir)/Scenarios/autonomy_fleet_dynamic_closure.yaml",Path.Combine(RepositoryRoot,"scenarios","autonomy_fleet_dynamic_closure.yaml"));
    }
}
