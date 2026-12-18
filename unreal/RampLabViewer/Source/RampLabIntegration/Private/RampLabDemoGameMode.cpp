#include "RampLabDemoGameMode.h"

#include "RampLabSimulationSubsystem.h"
#include "RampLabAirportEnvironment.h"
#include "RampLabIntegration.h"
#include "RampLabWorldActor.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/World.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

ARampLabDemoGameMode::ARampLabDemoGameMode()
{
    DefaultPawnClass = nullptr;
    // Keep the engine cloud material in the packaged dependency graph.
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> CloudMaterial(
        TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst"));
}

void ARampLabDemoGameMode::BeginPlay()
{
    Super::BeginPlay();

    // A Cesium globe routinely exceeds Unreal's conventional world bounds.
    GetWorld()->GetWorldSettings()->bEnableWorldBoundsChecks = false;

    auto* Viewer = GetWorld()->SpawnActor<ARampLabWorldActor>();
    GetWorld()->SpawnActor<ARampLabAirportEnvironment>();
    GetWorld()->SpawnActor<ASkyAtmosphere>();
    // An opt-in presentation profile keeps the reference lighting unchanged.
    // The profile is intended for the synthetic internship demonstration.
    const bool bCinematicLight = FParse::Param(FCommandLine::Get(), TEXT("RampLabCinematicLight"));
    const FRotator SunRotation = bCinematicLight
        ? FRotator(-27.0f, -35.0f, 0.0f) : FRotator(-52.0f, -35.0f, 0.0f);
    if (auto* Sun = GetWorld()->SpawnActor<ADirectionalLight>(FVector::ZeroVector, SunRotation)) {
        auto* SunComponent = CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent());
        SunComponent->SetMobility(EComponentMobility::Movable);
        SunComponent->SetIntensity(3.0f);
        SunComponent->SetLightColor(bCinematicLight
            ? FLinearColor(1.0f, 0.88f, 0.74f) : FLinearColor(1.0f, 0.94f, 0.84f));
        if (bCinematicLight)
            UE_LOG(LogRampLab, Display, TEXT("Synthetic demo presentation lighting: sun_elevation_deg=27"));
        SunComponent->SetCastShadows(true);
        SunComponent->SetAtmosphereSunLight(true);
    }
    if (auto* Sky = GetWorld()->SpawnActor<ASkyLight>()) {
        auto* SkyComponent = Sky->GetLightComponent();
        SkyComponent->SetMobility(EComponentMobility::Movable);
        // Raise broad ambient fill so open-cab GSE, aircraft gear and building
        // elevations remain legible beneath the fixed daylight sun direction.
        SkyComponent->SetIntensity(2.4f);
        // Demo Airport has a fixed sun and no dynamic weather or time of day.
        // Capture the authored sky once rather than rendering a real-time
        // cubemap update every frame on the integrated-GPU target.
        SkyComponent->SetRealTimeCapture(false);
        SkyComponent->RecaptureSky();
        UE_LOG(LogRampLab, Display, TEXT("Synthetic Demo Airport sky capture: realtime=false captured_once=true"));
    }
    if (auto* Subsystem = GetGameInstance()->GetSubsystem<URampLabSimulationSubsystem>()) {
        if (const auto* Snapshot = Subsystem->GetSnapshot(); Snapshot != nullptr
            && Snapshot->airport_design.has_value() && Snapshot->airport_design->name == "RampLab Demo Airport") {
            // Keep the synthetic airport at native output resolution. The previous
            // 60% internal scale blurred vehicle, aircraft, and pavement details;
            // current TAA GPU cost allows the fixed 1920x1200 views to render natively.
            if (auto* ScreenPercentage = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))) {
                ScreenPercentage->Set(100.0f, ECVF_SetByCode);
                UE_LOG(LogRampLab, Display, TEXT("Synthetic Demo Airport render scale set: screen_percentage=100 output_resolution_preserved=true"));
            }
            // Synthetic presentation only. A distant cloud layer gives the
            // low-angle demo cameras a readable sky without changing the
            // simulator or any airport geometry.
            if (auto* Clouds = GetWorld()->SpawnActor<AVolumetricCloud>()) {
                if (auto* CloudComponent = Clouds->FindComponentByClass<UVolumetricCloudComponent>()) {
                    CloudComponent->SetLayerBottomAltitude(2.0f);
                    CloudComponent->SetLayerHeight(1.5f);
                    CloudComponent->SetViewSampleCountScale(0.5f);
                    CloudComponent->SetShadowViewSampleCountScale(0.5f);
                }
            }
            if (auto* Haze = GetWorld()->SpawnActor<AExponentialHeightFog>()) {
                auto* Fog = Haze->GetComponent();
                // The cinematic profile softens the distant rural terrain while
                // leaving the nearby aircraft and apron clear. Reference views
                // retain the original lighting profile.
                Fog->SetFogDensity(bCinematicLight ? 0.004f : 0.001f);
                Fog->SetFogHeightFalloff(0.2f);
                Fog->SetFogInscatteringColor(FLinearColor(0.74f, 0.81f, 0.9f));
                Fog->SetFogMaxOpacity(bCinematicLight ? 0.55f : 0.18f);
                Fog->SetStartDistance(bCinematicLight ? 30000.0f : 60000.0f);
                UE_LOG(LogRampLab, Display, TEXT("Synthetic Demo Airport distance haze enabled: cinematic=%s"),
                    bCinematicLight ? TEXT("true") : TEXT("false"));
            }
        }
        if (FParse::Param(FCommandLine::Get(), TEXT("RampLabHideControlPanel")))
            Subsystem->InitializeViewer();
        else
            Subsystem->AttachControlPanel();
        if (FParse::Param(FCommandLine::Get(), TEXT("RampLabPresenterHUD")))
            Subsystem->AttachPresenterHud();
    }

    if (auto* Controller = GetWorld()->GetFirstPlayerController()) {
        Controller->SetViewTarget(Viewer);
        Controller->bShowMouseCursor = true;
        Controller->SetInputMode(FInputModeGameAndUI{});
    }
}
