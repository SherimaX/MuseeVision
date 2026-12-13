#pragma once

#include "Chenghuai/ChenghuaiGeometry.h"

/** 细墁. The shared lines of a paving course are in plan metres. All corners,
 * joints and notches are measured before a fired blank goes to the cutter. */
namespace ChenghuaiFloor
{
	namespace Kit = ChenghuaiKit;
	namespace CB = ChenghuaiBuild;

	constexpr double SquareModule = 0.410;   // Shoukang's north rooms, 方砖
	struct FRun { double First, Last; };

	// Start a course at its centre. The extra brick puts the next
	// course half a pitch out of phase across a covered gallery.
	inline TArray<FRun> Courses(double Start, double End, double Pitch, double Joint, bool bOffset = false)
	{
		int32 N = FMath::Max(1, FMath::CeilToInt((End - Start - 1.e-7) / Pitch));
		// Keep one-piece returns and avoid fragile strips at a kerb.
		if (bOffset && N > 1 && End - Start - (N - 1) * Pitch > 0.4 * Pitch) { ++N; }
		const double Centre = (Start + End) * 0.5;
		TArray<FRun> Runs;
		for (int32 I = 0; I < N; ++I)
		{
			const double Axis = Centre + (I - N * 0.5) * Pitch;
			Runs.Add(FRun{FMath::Max(Start, Axis) + Joint * 0.5, FMath::Min(End, Axis + Pitch) - Joint * 0.5});
		}
		return Runs;
	}

	// Measure the plinths and wall feet already built by this hall. Keep
	// the openings in the pavement even if a bay or a post size changes.
	inline TArray<FBox> Sockets(const CB::FChMeshes& Out, const FBox& Field, bool bSquare)
	{
		TArray<FBox> Result;
		for (int32 Part : {CB::StoneKerb, CB::BrickFine, CB::BrickHairline, CB::BrickPointed, CB::PlasterRoom})
		{
			const auto& P = Out[Part];
			for (int32 I = 0; I < P.Groups.Num(); ++I)
			{
				const auto& G = P.Groups[I];
				const bool bCommon = G.Name == TEXT("Column base") || G.Name == TEXT("Sill wall") || G.Name == TEXT("Back wall base");
				const bool bOuter = G.Name == TEXT("Drum base") || G.Name == TEXT("Kerb side") || G.Name == TEXT("Back wall plaster");
				if (!bCommon && !(bSquare && bOuter)) { continue; }
				const int32 End = P.Groups.IsValidIndex(I + 1) ? P.Groups[I + 1].FirstIndex : P.M.Indices.Num();
				FBox Foot(ForceInit);
				for (int32 J = G.FirstIndex; J < End; ++J) { Foot += P.M.Positions[P.M.Indices[J]] * 0.01; }
				if (!Foot.IsValid || !Field.Intersect(Foot)) { continue; }
				const FBox Contact = Foot.Overlap(Field);
				if (Contact.GetSize().GetMin() > 1.e-6) { Result.Add(Contact); }
			}
		}
		return Result;
	}

	/** Split the template at the obstructions. Each connected remainder
	 * gets one cut, including L returns. Two offcuts divided by a through
	 * wall need separate charts. Keep the real re-entrant corners. */
	inline void Fit(Kit::FPart& Part, const TCHAR* Name, const FBox& Blank, const TArray<FBox>& Holes)
	{
		TArray<double> X = {Blank.Min.X, Blank.Max.X}, Y = {Blank.Min.Y, Blank.Max.Y};
		TArray<FBox2D> Cuts;
		auto Split = [](TArray<double>& Lines, double At)
		{
			for (double N : Lines) { if (FMath::Abs(N - At) < 1.e-6) { return; } }
			Lines.Add(At);
		};
		for (const FBox& H : Holes)
		{
			if (!Blank.IntersectXY(H) || H.Min.Z >= Blank.Max.Z - 1.e-6) { continue; }
			const FBox Q = Blank.Overlap(H);
			if (Q.GetSize().X < 1.e-6 || Q.GetSize().Y < 1.e-6) { continue; }
			Split(X, Q.Min.X);
			Split(X, Q.Max.X);
			Split(Y, Q.Min.Y);
			Split(Y, Q.Max.Y);
			Cuts.Emplace(FVector2D(Q.Min), FVector2D(Q.Max));
		}
		if (!Cuts.Num()) { Kit::Box(Part, Name, Blank.Min, Blank.Max); return; }
		X.Sort();
		Y.Sort();
		const int32 Nx = X.Num() - 1, Ny = Y.Num() - 1;
		TArray<int32> Labels;
		for (int32 J = 0; J < Ny; ++J)
		{
			for (int32 I = 0; I < Nx; ++I)
			{
				const FVector2D Mid((X[I] + X[I + 1]) * 0.5, (Y[J] + Y[J + 1]) * 0.5);
				Labels.Add(Cuts.ContainsByPredicate([&](const FBox2D& Cut) { return Cut.IsInside(Mid); }) ? -1 : 0);
			}
		}
		TArray<int32> Pending;
		int32 Label = 0;
		for (int32 K = 0; K < Labels.Num(); ++K)
		{
			if (Labels[K] != 0) { continue; }
			++Label;
			auto Visit = [&](int32 At)
			{
				if (Labels.IsValidIndex(At) && !Labels[At]) { Labels[At] = Label; Pending.Add(At); }
			};
			Visit(K);
			while (Pending.Num())
			{
				const int32 At = Pending.Pop(EAllowShrinking::No);
				if (At % Nx) { Visit(At - 1); }
				if (At % Nx + 1 < Nx) { Visit(At + 1); }
				Visit(At - Nx);
				Visit(At + Nx);
			}
			Kit::GridSolid(Part, Name, X, Y, {Blank.Min.Z, Blank.Max.Z},
				[&](int32 I, int32 J, int32) { return Labels[J * Nx + I] == Label; });
		}
	}

	/** The stone kerb is 2 mm proud. The axis of the centre brick, or the
	 * centre joint with an even count, is the axis of the room. */
	inline void Lay(CB::FChMeshes& Out, const CB::FPavingField& Area)
	{
		const FBox& Field = Area.Bounds;
		const bool bGarden = Area.Part == CB::GardenTile;
		const bool bSquare = Area.Part == CB::FloorSmall || bGarden;
		// Local ground clay rests on tamped sand. Continue the square
		// joint through each roofed bay, as at the Astor Court.
		const TCHAR* Bedding = bGarden ? TEXT("Sand bed") : TEXT("Lime bed");
		const TCHAR* Brick = bSquare ? TEXT("Square brick") : TEXT("Jin brick");
		const TArray<FBox> Holes = Sockets(Out, Field, bSquare);
		auto& Floor = Out[Area.Part];
		const FVector Lo = Field.Min, Hi = Field.Max;
		const double Bed = Hi.Z - (bSquare ? 0.060 : 0.080);
		Fit(Floor, Bedding, FBox(Lo, FVector(Hi.X, Hi.Y, Bed)), Holes);
		for (const FBox& H : Holes)
		{
			// A post seat can bear within the bed or above it. Fit has
			// removed its entire footprint only if it penetrates the bed.
			const double From = H.Min.Z < Bed - 1.e-6 ? Lo.Z : Bed;
			if (H.Min.Z > From + 1.e-6)
			{
				Fit(Floor, Bedding, FBox(FVector(H.Min.X, H.Min.Y, From), FVector(H.Max.X, H.Max.Y, H.Min.Z)), Holes);
			}
		}

		// Fourteen 565 mm bricks share 10 mm of joint allowance across
		// the main floor. Carry that joint through the two ear rooms.
		constexpr double Joint = 0.010 / 14.0;
		const double Pitch = Area.Module + Joint;
		// Continuous joints run across the walk. Alternate the short
		// joints along its length. Rooms keep the straight grid.
		const bool bTranspose = Area.Bond == CB::EPavingBond::AlongY;
		const FVector A0 = bTranspose ? FVector(Lo.Y, Lo.X, Lo.Z) : Lo;
		const FVector A1 = bTranspose ? FVector(Hi.Y, Hi.X, Hi.Z) : Hi;
		const TArray<FRun> Columns = Courses(A0.X, A1.X, Pitch, Joint);
		const TArray<FRun> Rows = Courses(A0.Y, A1.Y, Pitch, Joint);
		const TArray<FRun> Half = Area.Bond == CB::EPavingBond::Straight
			? TArray<FRun>() : Courses(A0.Y, A1.Y, Pitch, Joint, true);
		auto Set = [&](double A, double B, double C, double D, bool bJoint)
		{
			// Scrape the squeezed oil paste and wet-grind the laid field
			// as one face. The remaining local relief comes from the cut.
			const FBox Tile = bTranspose ? FBox(FVector(C, A, Bed), FVector(D, B, Hi.Z))
				: FBox(FVector(A, C, Bed), FVector(B, D, Hi.Z));
			Fit(Floor, bJoint ? TEXT("Oil putty") : Brick, Tile, Holes);
		};
		double Start = A0.X;
		int32 Index = 0;
		for (const FRun& Column : Columns)
		{
			Set(Start, Column.First, A0.Y, A1.Y, true);
			double From = A0.Y;
			const TArray<FRun>& Course = Index % 2 && Half.Num() ? Half : Rows;
			++Index;
			for (const FRun& Row : Course)
			{
				Set(Column.First, Column.Last, From, Row.First, true);
				Set(Column.First, Column.Last, Row.First, Row.Last, false);
				From = Row.Last;
			}
			Set(Column.First, Column.Last, From, A1.Y, true);
			Start = Column.Last;
		}
		Set(Start, A1.X, A0.Y, A1.Y, true);
	}
}
