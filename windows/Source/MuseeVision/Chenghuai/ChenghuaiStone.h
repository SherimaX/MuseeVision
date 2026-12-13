#pragma once

#include "ChenghuaiKit.h"

/** Set out one continuous course as independent dressed lengths. Coordinates
 * are in the frame of the platform. All distances are in metres. */
namespace ChenghuaiStone
{
	/** Rub the exposed top edge of a square column seat. The vertical faces
	 * keep the full footprint against the fitted bricks below the 2 mm step.
	 * The four short rolls meet at mitres. The drum bears on a level face. */
	inline void ColumnBase(ChenghuaiKit::FPart& Stone, const FVector& Centre, double Side)
	{
		using ChenghuaiKit::FMeshData;
		constexpr double Radius = 0.0018;
		constexpr int32 Divisions = 4;
		const double Half = 0.5 * Side;
		const double Inner = Half - Radius;
		Stone.Begin(TEXT("Column base"));
		FMeshData& M = Stone.M;
		M.Box(Centre - FVector(Half, Half, Half), Centre + FVector(Half, Half, -Radius),
			  FMeshData::AllFaces & ~FMeshData::PosZ);
		for (const FVector& Out : {FVector(1, 0, 0), FVector(0, 1, 0), FVector(-1, 0, 0), FVector(0, -1, 0)})
		{
			const FVector Along(-Out.Y, Out.X, 0);
			const int32 First = M.Positions.Num();
			for (int32 I = 0; I <= Divisions; ++I)
			{
				const double Angle = I * (0.5 * UE_DOUBLE_PI / Divisions);
				const FVector Normal = Out * FMath::Cos(Angle) + FVector::UpVector * FMath::Sin(Angle);
				const FVector Mid = Centre + Out * Inner + (Normal - FVector::UpVector) * Radius;
				const double Span = Inner + Radius * FMath::Cos(Angle);
				M.Vertex(Mid - Along * Span, Normal, FVector2D(-Span, -Radius * Angle));
				M.Vertex(Mid + Along * Span, Normal, FVector2D( Span, -Radius * Angle));
				if (I)
				{
					const int32 Start = First + 2 * (I - 1);
					M.Quad(Start, Start + 1, Start + 3, Start + 2);
				}
			}
		}
		M.Rect(Centre + FVector(-Inner, -Inner, 0), Centre + FVector(Inner, -Inner, 0),
			   Centre + FVector(Inner, Inner, 0), Centre + FVector(-Inner, Inner, 0), FVector::UpVector);
	}

	/** Square on the bearing bed. On a tread only the exposed side
	 * rolls over, leaving a square shoulder against the next riser. */
	inline ChenghuaiKit::FProfile DressedProfile(double Width, double Height, double Radius, double ExposedSide = 0.0)
	{
		const double W = Width * 0.5, D = Height * 0.5;
		ChenghuaiKit::FProfile P;
		P.bClosed = true;
		P.Add(-W, -D).Add(W, -D);
		for (const double Side : {1.0, -1.0})
		{
			if (ExposedSide * Side < 0.0)
			{
				P.Add(Side * W, D);
				continue;
			}
			for (int32 I = 0; I <= 3; ++I)
			{
				const double T = (I + (Side > 0.0 ? 0 : 3)) * (UE_DOUBLE_PI / 6.0);
				P.Add(Side * (W - Radius) + Radius * FMath::Cos(T), D - Radius + Radius * FMath::Sin(T), I > 0 && I < 3);
			}
		}
		return P;
	}

	inline void Course(ChenghuaiKit::FPart& Stone, const TCHAR* Name, const ChenghuaiKit::FLocal& L,
		double U0, double U1, double V0, double V1, double Base, double Top,
		const TArray<double>* Columns = nullptr, bool bFoot = false, TArray<double>* OutJoints = nullptr)
	{
		// The lower and upper courses are set out separately. In the visible
		// row, keep the joints off the projected column seats.
		const bool bU = U1 - U0 >= V1 - V0;
		const double Start = bU ? U0 : V0, End = bU ? U1 : V1;
		const double Length = End - Start;
		const double Width = bU ? V1 - V0 : U1 - U0;
		const int32 Count = FMath::Max(1, FMath::CeilToInt32(Length / (bFoot ? 1.68 : 1.92)));
		const double Pitch = Length / Count;
		constexpr double HalfSeam = 0.0015;
		const FVector Centre = L.P(U0, V0, Base);
		const int32 Key = FMath::RoundToInt32(Centre.X * 83.0 + Centre.Y * 97.0 + Top * 233.0);
		const double R = bFoot ? 0.0 : 0.003;

		auto Set = [&](const TCHAR* Label, double A, double B)
		{
			const double Z = (Base + Top) * 0.5;
			auto OnAxis = [&](double T)
			{
				return bU ? L.P(T, 0.5 * (V0 + V1), Z) : L.P(0.5 * (U0 + U1), T, Z);
			};
			if (bFoot)
			{
				ChenghuaiKit::LBox(Stone, Label, L, bU ? A : U0, bU ? B : U1, bU ? V0 : A, bU ? V1 : B, Base, Top);
			}
			else
			{
				ChenghuaiKit::SweepSolid(Stone, Label, ChenghuaiKit::RunFrames(OnAxis(A), OnAxis(B), bU ? L.V3() : L.U3()),
					DressedProfile(Width, Top - Base, R));
			}
		};
		double A = Start;
		for (int32 I = 1; I < Count; ++I)
		{
			const double Mid = Start + I * Pitch;
			double Joint = Mid + (ChenghuaiKit::Hash01(Key, I) - 0.5) * 0.19 * Pitch;
			if (bU && Columns)
			{
				for (double U : *Columns)
				{
					if (FMath::Abs(Joint - U) < 0.315)
					{
						Joint = U + (Mid < U ? -0.315 : 0.315);
					}
				}
			}
			Joint = FMath::Clamp(Joint, Mid - 0.24 * Pitch, Mid + 0.24 * Pitch);
			if (OutJoints) { OutJoints->Add(Joint); }
			Set(Name, A, Joint - HalfSeam);
			Set(TEXT("Lime pointing"), Joint - HalfSeam, Joint + HalfSeam);
			A = Joint + HalfSeam;
		}
		Set(Name, A, End);
	}
}
