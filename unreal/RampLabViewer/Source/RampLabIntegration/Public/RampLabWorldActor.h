#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RampLabAirportPlacement.h"
#include "FrameGrabber.h"

#include <vector>

#include "RampLabWorldActor.generated.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class UCameraComponent;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UProceduralMeshComponent;
class UInstancedStaticMeshComponent;
class UTextRenderComponent;
class AStaticMeshActor;
class URampLabLidarSensorComponent;
class URampLabCameraSensorComponent;
struct FLinearColor;
namespace airside { struct SimulationSnapshot; struct Vec2; namespace autonomy { struct AutonomySnapshot; struct FleetVehicleSnapshot; } }

UCLASS()
class RAMPLABINTEGRATION_API ARampLabWorldActor final : public AActor
{
    GENERATED_BODY()

public:
    ARampLabWorldActor();
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;

private:
    void BuildTopology(const airside::SimulationSnapshot& Snapshot);
    void ClearTopology();
    void Reconcile(const airside::SimulationSnapshot& Snapshot, float DeltaSeconds);
    void BuildAutonomyTopology(const airside::autonomy::AutonomySnapshot& Snapshot);
    void ReconcileAutonomy(const airside::autonomy::AutonomySnapshot& Snapshot);
    void ReconcileFleet(const std::vector<airside::autonomy::FleetVehicleSnapshot>& Snapshots);
    void ToggleDebugVisualization();
    void MaybeCapture();
    void TickVideoCapture();
    void CompleteVideoCapture();
    void UpdateCamera(float DeltaSeconds);
    void ApplyCameraPreset(const FString& Preset);
    UStaticMeshComponent* CreateMeshComponent(const FString& Prefix, uint32 Id, UStaticMesh* Mesh);
    AStaticMeshActor* CreateMirrorActor(const FString& Prefix, uint32 Id, UStaticMesh* Mesh);
    UTextRenderComponent* CreateLabel(const FString& Prefix, uint32 Id);
    UMaterialInstanceDynamic* CreateMaterial(const FLinearColor& Color);
    FVector ToWorld(airside::Vec2 Meters, float HeightCm = 0.0f) const;

    UPROPERTY() TObjectPtr<USceneComponent> SceneRoot;
    UPROPERTY() TObjectPtr<UCameraComponent> CameraComponent;
    UPROPERTY() TObjectPtr<UStaticMesh> CubeMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> CylinderMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> ConeMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> SphereMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> RegionalAircraftMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> AmvlabA320WithCc0GearMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0TwinTurbopropCommuterMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0RegionalJetAirlinerMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> Cc0MidsizeBusinessJetMesh;
    UPROPERTY() TObjectPtr<UMaterialInterface> AircraftLiveryAmberMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> AircraftLiveryForestMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> AircraftLiverySlateMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> AircraftLiveryPearlMaterial;
    UPROPERTY() TObjectPtr<UStaticMesh> FuelServiceVehicleMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> BaggageServiceVehicleMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> PushbackServiceVehicleMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> BaggageCartMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> BaggageCartVariant1Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> BaggageCartVariant2Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> BaggageCartVariant3Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyBaggageTractorMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyBaggageCart1Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyBaggageCart2Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyBaggageCart3Mesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyTractorWheelLeftMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyTractorWheelRightMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyCartWheelLeftMesh;
    UPROPERTY() TObjectPtr<UStaticMesh> TevyCartWheelRightMesh;
    UPROPERTY() TObjectPtr<UMaterialInterface> BaseMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> RoadOpenMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> RoadClosedMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ActiveRouteMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AircraftRouteMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GroundVehicleRouteMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> SharedRouteMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> RunwayCrossingRouteMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GateOpenMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GateOccupiedMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AircraftMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AircraftEngineMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AircraftGearMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AircraftGlassMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AircraftCockpitFrameMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AircraftAccentMaterial;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> AircraftAccentVariants;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> AircraftShellVariants;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> FuelMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> FuelHoseMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> BaggageMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> AutonomyMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> GnssMaterial;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ObstacleMaterial;
    UPROPERTY() TObjectPtr<AStaticMeshActor> AutonomyVehicleActor;
    UPROPERTY() TObjectPtr<AStaticMeshActor> GnssMarkerActor;
    UPROPERTY() TObjectPtr<URampLabLidarSensorComponent> AutonomyLidarSensor;
    UPROPERTY() TObjectPtr<URampLabCameraSensorComponent> AutonomyCameraSensor;
    UPROPERTY() TArray<TObjectPtr<AStaticMeshActor>> AutonomyObstacleActors;

    UPROPERTY() TMap<uint32, TObjectPtr<UStaticMeshComponent>> RoadMeshes;
    UPROPERTY() TMap<uint32, TObjectPtr<UStaticMeshComponent>> RouteNodeMeshes;
    UPROPERTY() TMap<uint32, TObjectPtr<UTextRenderComponent>> RouteNodeLabels;
    UPROPERTY() TMap<uint32, TObjectPtr<UStaticMeshComponent>> ClosureBarriers;
    UPROPERTY() TMap<uint32, TObjectPtr<AStaticMeshActor>> GateActors;
    UPROPERTY() TMap<uint32, TObjectPtr<AStaticMeshActor>> AircraftActors;
    UPROPERTY() TMap<uint32, TObjectPtr<AStaticMeshActor>> AircraftWingActors;
    UPROPERTY() TMap<uint32, TObjectPtr<UInstancedStaticMeshComponent>> AircraftCabinWindows;
    // Presentation-only tire contact shading on the fitted synthetic A320.
    UPROPERTY() TObjectPtr<UMaterialInterface> AircraftContactMaterial;
    UPROPERTY() TMap<uint32, TObjectPtr<UProceduralMeshComponent>> AircraftContactShadows;
    TMap<uint32, TArray<AStaticMeshActor*>> AircraftDetailActors;
    struct FAircraftPresentationPose {
        FVector PreviousPosition{FVector::ZeroVector};
        FVector CurrentPosition{FVector::ZeroVector};
        float PreviousYaw{0.0f};
        float CurrentYaw{0.0f};
        int64 PreviousSecond{0};
        int64 CurrentSecond{0};
    };
    TMap<uint32, FAircraftPresentationPose> AircraftPresentationPoses;
    UPROPERTY() TMap<uint32, TObjectPtr<AStaticMeshActor>> VehicleActors;
    UPROPERTY() TMap<uint32, TObjectPtr<AStaticMeshActor>> VehicleDetailActors;
    TMap<uint32, TArray<AStaticMeshActor*>> VehicleAccessoryActors;
    TMap<uint32, TArray<AStaticMeshActor*>> VehicleCartActors;
    TMap<uint32, TArray<UInstancedStaticMeshComponent*>> VehicleWheelComponents;
    TMap<uint32, TArray<FVector>> BaggageVehicleTrails;
    TMap<uint32, double> BaggageVehicleArticulationLogSeconds;
    TMap<uint32, FVector> BaggageVehiclePreviousRenderedPositions;
    TMap<uint32, float> BaggageVehicleWheelRollDegrees;
    TMap<uint32, TArray<FVector>> BaggageCartPreviousRenderedPositions;
    TMap<uint32, TArray<float>> BaggageCartWheelRollDegrees;
    TMap<uint32, TArray<AStaticMeshActor*>> VehicleServiceHoseActors;
    UPROPERTY() TMap<uint32, TObjectPtr<UTextRenderComponent>> GateLabels;
    UPROPERTY() TMap<uint32, TObjectPtr<UTextRenderComponent>> AircraftLabels;
    UPROPERTY() TMap<uint32, TObjectPtr<UTextRenderComponent>> VehicleLabels;
    UPROPERTY() TMap<FString, TObjectPtr<AStaticMeshActor>> FleetVehicleActors;
    UPROPERTY() TMap<FString, TObjectPtr<UTextRenderComponent>> FleetVehicleLabels;
    bool bTopologyBuilt{false};
    uint32 TopologyGeneration{0};
    uint32 MirrorActorSerial{0};
    uint32 FollowVehicleIdOverride{0};
    uint32 DemoBaggageVehicleId{0};
    uint32 DemoBaggageAircraftId{0};
    int64 LastDemoBaggageWorkSimulationSecond{-1};
    float FollowVehicleDistanceOverrideCm{0.0f};
    bool bCaptureRun{false};
    bool bVideoCaptureEnabled{false};
    bool bVideoCaptureStopping{false};
    bool bVideoCaptureComplete{false};
    bool bVideoCaptureFailed{false};
    bool bVideoCaptureScheduleInitialized{false};
    bool bFixedCameraPresentation{false};
    bool bDebugVisualization{false};
    int32 CaptureStage{0};
    float CaptureExitCountdown{-1.0f};
    FString VideoCaptureDirectory;
    int32 VideoCaptureFps{0};
    int32 VideoCaptureTargetFrames{0};
    int32 VideoCaptureRequestedFrames{0};
    int32 VideoCaptureProcessedFrames{0};
    int32 VideoCaptureViewportWidth{0};
    int32 VideoCaptureViewportHeight{0};
    double VideoCaptureDelaySeconds{0.0};
    double VideoCaptureStartWallSeconds{0.0};
    double VideoCaptureNextFrameWallSeconds{0.0};
    TUniquePtr<FFrameGrabber> VideoFrameGrabber;
    TArray<uint8> VideoCaptureChunkBuffer;
    int32 VideoCaptureChunkIndex{0};
    TSharedPtr<FThreadSafeCounter, ESPMode::ThreadSafe> VideoCaptureWritesInFlight;
    TSharedPtr<FThreadSafeCounter, ESPMode::ThreadSafe> VideoCaptureWriteErrors;
    int32 DemoCameraStage{-1};
#if !UE_BUILD_SHIPPING
    bool bCameraHoldCheck{false};
    int32 CameraHoldCheckStage{0};
    bool bCameraHoldCheckPassed{true};
#endif
    FVector DemoCameraTransitionStartLocation{FVector::ZeroVector};
    FRotator DemoCameraTransitionStartRotation{FRotator::ZeroRotator};
    float DemoCameraTransitionElapsed{0.0f};
    bool bDemoCameraTransitionActive{false};
    FRampLabAirportPlacement Placement;
    FVector CameraFocus{FVector::ZeroVector};
    float CameraDistance{62000.0f};
    float CameraYaw{-35.0f};
    float CameraPitch{-52.0f};
    FString AppliedCameraPreset;
    FString BuiltScenario;
    FString PerformanceReceiptPath;
    double RuntimeWallSeconds{0.0};
    uint64 RuntimeFrames{0};
    double NextPerformanceReportSeconds{5.0};
    uint32 StreamingStallFrames{0};
    float MaximumFrameDeltaSeconds{0.0f};
    bool bPerformanceReported{false};
    bool bAutonomyTopologyBuilt{false};
    double LastAutonomyTrailSampleTime{-1.0};
    double LastSurfaceRouteDrawWallSeconds{-1.0};
    TArray<FVector> AutonomyTrail;
};
